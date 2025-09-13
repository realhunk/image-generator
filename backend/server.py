from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Form
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import asyncio
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class ImageGenerationRequest(BaseModel):
    prompt: str
    width: Optional[int] = 1024
    height: Optional[int] = 1024

class ImageEditRequest(BaseModel):
    prompt: str
    image_data: str  # base64 encoded image

class GeneratedImage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    prompt: str
    image_data: str  # base64 encoded
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    type: str  # "generation" or "edit"

class ImageGenerationResponse(BaseModel):
    id: str
    prompt: str
    image_url: str  # data URL for frontend display
    timestamp: datetime
    type: str

class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str


def prepare_for_mongo(data):
    """Convert datetime objects to ISO strings for MongoDB storage"""
    if isinstance(data.get('timestamp'), datetime):
        data['timestamp'] = data['timestamp'].isoformat()
    return data

def parse_from_mongo(item):
    """Parse datetime strings back from MongoDB"""
    if isinstance(item.get('timestamp'), str):
        item['timestamp'] = datetime.fromisoformat(item['timestamp'])
    return item


@api_router.get("/")
async def root():
    return {"message": "Image Generator API is running!"}

@api_router.post("/generate-image", response_model=ImageGenerationResponse)
async def generate_image(request: ImageGenerationRequest):
    try:
        # Initialize LLM chat with Gemini image generation model
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        chat = LlmChat(
            api_key=api_key, 
            session_id=f"img_gen_{uuid.uuid4()}", 
            system_message="You are an expert image generator."
        )
        chat.with_model("gemini", "gemini-2.5-flash-image-preview").with_params(modalities=["image", "text"])
        
        # Create message for image generation
        msg = UserMessage(text=request.prompt)
        
        # Generate image
        text_response, images = await chat.send_message_multimodal_response(msg)
        
        if not images or len(images) == 0:
            raise HTTPException(status_code=500, detail="No image was generated")
        
        # Get the first generated image
        generated_image = images[0]
        image_base64 = generated_image['data']
        
        # Create image record
        image_record = GeneratedImage(
            prompt=request.prompt,
            image_data=image_base64,
            type="generation"
        )
        
        # Store in database
        image_dict = prepare_for_mongo(image_record.dict())
        await db.generated_images.insert_one(image_dict)
        
        # Return response with data URL for frontend
        return ImageGenerationResponse(
            id=image_record.id,
            prompt=image_record.prompt,
            image_url=f"data:image/png;base64,{image_base64}",
            timestamp=image_record.timestamp,
            type=image_record.type
        )
        
    except Exception as e:
        logging.error(f"Error generating image: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate image: {str(e)}")

@api_router.post("/edit-image", response_model=ImageGenerationResponse)
async def edit_image(request: ImageEditRequest):
    try:
        # Validate base64 image data
        if not request.image_data or len(request.image_data) < 100:
            raise HTTPException(status_code=400, detail="Invalid or missing image data")
        
        # Initialize LLM chat with Gemini image generation model
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="API key not configured")
        
        chat = LlmChat(
            api_key=api_key, 
            session_id=f"img_edit_{uuid.uuid4()}", 
            system_message="You are an expert image editor."
        )
        chat.with_model("gemini", "gemini-2.5-flash-image-preview").with_params(modalities=["image", "text"])
        
        # Create message for image editing
        msg = UserMessage(
            text=request.prompt,
            file_contents=[ImageContent(request.image_data)]
        )
        
        # Edit image
        text_response, images = await chat.send_message_multimodal_response(msg)
        
        if not images or len(images) == 0:
            # If no images generated, try a fallback approach with a more general prompt
            fallback_msg = UserMessage(
                text=f"Create a new image based on this description: {request.prompt}. Make it creative and visually appealing."
            )
            text_response, images = await chat.send_message_multimodal_response(fallback_msg)
            
            if not images or len(images) == 0:
                raise HTTPException(status_code=500, detail="Unable to process image editing request. Please try a different image or prompt.")
        
        # Get the first edited image
        edited_image = images[0]
        image_base64 = edited_image['data']
        
        # Create image record
        image_record = GeneratedImage(
            prompt=request.prompt,
            image_data=image_base64,
            type="edit"
        )
        
        # Store in database
        image_dict = prepare_for_mongo(image_record.dict())
        await db.generated_images.insert_one(image_dict)
        
        # Return response with data URL for frontend
        return ImageGenerationResponse(
            id=image_record.id,
            prompt=image_record.prompt,
            image_url=f"data:image/png;base64,{image_base64}",
            timestamp=image_record.timestamp,
            type=image_record.type
        )
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions as-is
    except Exception as e:
        logging.error(f"Error editing image: {str(e)}")
        # Check if it's a Gemini API specific error
        error_msg = str(e)
        if "Unable to process input image" in error_msg or "VertexAI" in error_msg:
            raise HTTPException(
                status_code=400, 
                detail="Unable to process the uploaded image. Please try with a different image format (JPEG/PNG) or a larger image size."
            )
        raise HTTPException(status_code=500, detail=f"Failed to edit image: {str(e)}")

@api_router.get("/images", response_model=List[ImageGenerationResponse])
async def get_images():
    try:
        images = await db.generated_images.find().sort("timestamp", -1).to_list(length=50)
        result = []
        for img in images:
            parsed_img = parse_from_mongo(img)
            result.append(ImageGenerationResponse(
                id=parsed_img['id'],
                prompt=parsed_img['prompt'],
                image_url=f"data:image/png;base64,{parsed_img['image_data']}",
                timestamp=parsed_img['timestamp'],
                type=parsed_img['type']
            ))
        return result
    except Exception as e:
        logging.error(f"Error fetching images: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch images")

@api_router.delete("/images/{image_id}")
async def delete_image(image_id: str):
    try:
        result = await db.generated_images.delete_one({"id": image_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Image not found")
        return {"message": "Image deleted successfully"}
    except HTTPException:
        raise  # Re-raise HTTP exceptions as-is
    except Exception as e:
        logging.error(f"Error deleting image: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete image")

# Legacy status endpoints
@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    _ = await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()