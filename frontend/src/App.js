import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Button } from './components/ui/button';
import { Textarea } from './components/ui/textarea';
import { Input } from './components/ui/input';
import { Badge } from './components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { toast, Toaster } from 'sonner';
import { Loader2, Download, Trash2, Sparkles, Edit3, Image as ImageIcon, Images as Gallery } from 'lucide-react';
import axios from 'axios';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [prompt, setPrompt] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedImages, setGeneratedImages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedImage, setSelectedImage] = useState(null);
  const [editPrompt, setEditPrompt] = useState('');
  const [isEditing, setIsEditing] = useState(false);
  const [uploadedImage, setUploadedImage] = useState(null);

  useEffect(() => {
    fetchImages();
  }, []);

  const fetchImages = async () => {
    try {
      setIsLoading(true);
      const response = await axios.get(`${API}/images`);
      setGeneratedImages(response.data);
    } catch (error) {
      console.error('Error fetching images:', error);
      toast.error('Failed to load images');
    } finally {
      setIsLoading(false);
    }
  };

  const generateImage = async () => {
    if (!prompt.trim()) {
      toast.error('Please enter a prompt');
      return;
    }

    try {
      setIsGenerating(true);
      const response = await axios.post(`${API}/generate-image`, {
        prompt: prompt.trim(),
        width: 1024,
        height: 1024
      });

      setGeneratedImages(prev => [response.data, ...prev]);
      setPrompt('');
      toast.success('Image generated successfully!');
    } catch (error) {
      console.error('Error generating image:', error);
      toast.error(error.response?.data?.detail || 'Failed to generate image');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleImageUpload = (event) => {
    const file = event.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const base64 = e.target.result.split(',')[1]; // Remove data:image/...;base64, prefix
        setUploadedImage(base64);
      };
      reader.readAsDataURL(file);
    }
  };

  const editImage = async () => {
    if (!editPrompt.trim() || !uploadedImage) {
      toast.error('Please upload an image and enter edit instructions');
      return;
    }

    try {
      setIsEditing(true);
      const response = await axios.post(`${API}/edit-image`, {
        prompt: editPrompt.trim(),
        image_data: uploadedImage
      });

      setGeneratedImages(prev => [response.data, ...prev]);
      setEditPrompt('');
      setUploadedImage(null);
      toast.success('Image edited successfully!');
    } catch (error) {
      console.error('Error editing image:', error);
      toast.error(error.response?.data?.detail || 'Failed to edit image');
    } finally {
      setIsEditing(false);
    }
  };

  const downloadImage = async (imageUrl, prompt, id) => {
    try {
      const link = document.createElement('a');
      link.href = imageUrl;
      link.download = `generated-image-${id}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      toast.success('Image downloaded!');
    } catch (error) {
      toast.error('Failed to download image');
    }
  };

  const deleteImage = async (imageId) => {
    try {
      await axios.delete(`${API}/images/${imageId}`);
      setGeneratedImages(prev => prev.filter(img => img.id !== imageId));
      toast.success('Image deleted successfully');
    } catch (error) {
      console.error('Error deleting image:', error);
      toast.error('Failed to delete image');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-teal-50 to-cyan-50">
      <div className="container mx-auto px-4 py-8 max-w-6xl">
        <div className="text-center mb-12">
          <div className="flex items-center justify-center mb-6">
            <div className="bg-gradient-to-r from-emerald-500 to-teal-600 p-4 rounded-2xl shadow-lg">
              <Sparkles className="w-12 h-12 text-white" />
            </div>
          </div>
          <h1 className="text-5xl font-bold bg-gradient-to-r from-emerald-600 to-teal-600 bg-clip-text text-transparent mb-4">
            Nano Banana
          </h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Create stunning images with AI magic. Generate from text or edit existing images with Gemini's Nano Banana model.
          </p>
        </div>

        <Tabs defaultValue="generate" className="space-y-8">
          <TabsList className="grid w-full max-w-md mx-auto grid-cols-2 bg-white shadow-lg">
            <TabsTrigger value="generate" className="flex items-center gap-2">
              <ImageIcon className="w-4 h-4" />
              Generate
            </TabsTrigger>
            <TabsTrigger value="edit" className="flex items-center gap-2">
              <Edit3 className="w-4 h-4" />
              Edit
            </TabsTrigger>
          </TabsList>

          <TabsContent value="generate">
            <Card className="backdrop-blur-sm bg-white/80 border-0 shadow-xl">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-emerald-700">
                  <Sparkles className="w-5 h-5" />
                  Generate New Image
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-3">
                    Optional: Upload a reference image (for image-to-image generation)
                  </label>
                  <Input
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    className="file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-emerald-50 file:text-emerald-700 hover:file:bg-emerald-100 mb-3"
                  />
                  {uploadedImage && (
                    <div className="mt-4 relative">
                      <img
                        src={`data:image/png;base64,${uploadedImage}`}
                        alt="Reference"
                        className="max-w-xs h-auto rounded-lg shadow-md"
                      />
                      <Button
                        onClick={() => setUploadedImage(null)}
                        size="sm"
                        variant="outline"
                        className="absolute top-2 right-2 bg-white/80 hover:bg-white"
                      >
                        ✕
                      </Button>
                    </div>
                  )}
                </div>
                <Textarea
                  placeholder={uploadedImage 
                    ? "Describe how you want to modify or enhance the uploaded image... (e.g., 'Make this image more vibrant and add magical sparkles')"
                    : "Describe the image you want to create... (e.g., 'A majestic dragon flying over a crystal castle under the northern lights')"
                  }
                  className="min-h-[120px] text-lg resize-none focus:ring-2 focus:ring-emerald-500 border-gray-200"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                />
                <Button
                  onClick={uploadedImage ? editImage : generateImage}
                  disabled={(uploadedImage ? isEditing : isGenerating) || !prompt.trim()}
                  className={`w-full py-6 text-lg font-semibold rounded-xl shadow-lg hover:shadow-xl transition-all duration-300 ${
                    ((uploadedImage ? isEditing : isGenerating) || !prompt.trim())
                      ? 'bg-gray-300 text-gray-500 cursor-not-allowed' 
                      : 'bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-600 hover:to-teal-700 text-white'
                  }`}
                >
                  {uploadedImage ? (
                    isEditing ? (
                      <>
                        <Loader2 className="w-5 h-5 animate-spin mr-2" />
                        Transforming Image...
                      </>
                    ) : (
                      <>
                        <Edit3 className="w-5 h-5 mr-2" />
                        Transform Image
                      </>
                    )
                  ) : (
                    isGenerating ? (
                      <>
                        <Loader2 className="w-5 h-5 animate-spin mr-2" />
                        Creating Magic...
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-5 h-5 mr-2" />
                        Generate Image
                      </>
                    )
                  )}
                </Button>
                {uploadedImage && (
                  <p className="text-sm text-emerald-600 text-center">
                    🎨 Image-to-image mode: Your uploaded image will be used as a reference for generation
                  </p>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="edit">
            <Card className="backdrop-blur-sm bg-white/80 border-0 shadow-xl">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-emerald-700">
                  <Edit3 className="w-5 h-5" />
                  Edit Existing Image
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-3">
                    Upload Image to Edit
                  </label>
                  <Input
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    className="file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-emerald-50 file:text-emerald-700 hover:file:bg-emerald-100"
                  />
                  {uploadedImage && (
                    <div className="mt-4">
                      <img
                        src={`data:image/png;base64,${uploadedImage}`}
                        alt="Uploaded"
                        className="max-w-xs h-auto rounded-lg shadow-md"
                      />
                    </div>
                  )}
                </div>
                <Textarea
                  placeholder="Describe how you want to edit the image... (e.g., 'Change the background to a sunset beach scene')"
                  className="min-h-[120px] text-lg resize-none focus:ring-2 focus:ring-emerald-500 border-gray-200"
                  value={editPrompt}
                  onChange={(e) => setEditPrompt(e.target.value)}
                />
                <Button
                  onClick={editImage}
                  disabled={isEditing || !editPrompt.trim() || !uploadedImage}
                  className={`w-full py-6 text-lg font-semibold rounded-xl shadow-lg hover:shadow-xl transition-all duration-300 ${
                    isEditing || !editPrompt.trim() || !uploadedImage
                      ? 'bg-gray-300 text-gray-500 cursor-not-allowed' 
                      : 'bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-600 hover:to-teal-700 text-white'
                  }`}
                >
                  {isEditing ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin mr-2" />
                      Editing Image...
                    </>
                  ) : (
                    <>
                      <Edit3 className="w-5 h-5 mr-2" />
                      Edit Image
                    </>
                  )}
                </Button>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        <div className="mt-12">
          <div className="flex items-center justify-between mb-8">
            <h2 className="text-3xl font-bold text-gray-800 flex items-center gap-3">
              <Gallery className="w-8 h-8 text-emerald-600" />
              Your Creations
            </h2>
            <Button
              onClick={fetchImages}
              variant="outline"
              className="border-emerald-200 text-emerald-700 hover:bg-emerald-50"
            >
              Refresh Gallery
            </Button>
          </div>

          {isLoading ? (
            <div className="flex justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-emerald-600" />
            </div>
          ) : generatedImages.length === 0 ? (
            <Card className="backdrop-blur-sm bg-white/60 border-0 shadow-lg">
              <CardContent className="text-center py-16">
                <ImageIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
                <p className="text-xl text-gray-500 mb-2">No images yet</p>
                <p className="text-gray-400">Start creating amazing images above!</p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {generatedImages.map((image) => (
                <Card key={image.id} className="backdrop-blur-sm bg-white/80 border-0 shadow-xl hover:shadow-2xl transition-all duration-300 group">
                  <CardContent className="p-0">
                    <div className="relative overflow-hidden">
                      <img
                        src={image.image_url}
                        alt={image.prompt}
                        className="w-full h-64 object-cover rounded-t-lg group-hover:scale-105 transition-transform duration-300"
                      />
                      <div className="absolute top-3 right-3">
                        <Badge variant={image.type === 'generation' ? 'default' : 'secondary'} className="bg-white/90 text-gray-700">
                          {image.type === 'generation' ? 'Generated' : 'Edited'}
                        </Badge>
                      </div>
                    </div>
                    <div className="p-6">
                      <p className="text-sm text-gray-600 mb-4 line-clamp-2">{image.prompt}</p>
                      <div className="text-xs text-gray-400 mb-4">
                        {new Date(image.timestamp).toLocaleDateString()} at{' '}
                        {new Date(image.timestamp).toLocaleTimeString()}
                      </div>
                      <div className="flex gap-2">
                        <Button
                          onClick={() => downloadImage(image.image_url, image.prompt, image.id)}
                          size="sm"
                          className="flex-1 bg-emerald-500 hover:bg-emerald-600 text-white"
                        >
                          <Download className="w-4 h-4 mr-1" />
                          Download
                        </Button>
                        <Button
                          onClick={() => deleteImage(image.id)}
                          size="sm"
                          variant="outline"
                          className="border-red-200 text-red-600 hover:bg-red-50"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>
      <Toaster 
        position="top-right"
        richColors
        closeButton
      />
    </div>
  );
}

export default App;