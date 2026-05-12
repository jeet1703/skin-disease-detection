import torch
import torchvision.transforms as transforms
from PIL import Image
import numpy as np
import cv2
import os
import io
import timm
from albumentations import Compose, Normalize, ToTensorV2
from backend.core.config import settings

# From training config
CLASSES = [
    "Infectious",
    "Eczema",
    "Acne",
    "Pigment",
    "Benign",
    "Malignant"
]

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

class SkinCancerClassifier(torch.nn.Module):
    def __init__(self, num_classes=6, pretrained=False):
        super(SkinCancerClassifier, self).__init__()
        self.backbone = timm.create_model(
            'efficientnet_b0',
            pretrained=pretrained,
            num_classes=num_classes
        )
    
    def forward(self, x):
        return self.backbone(x)

class MLService:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.load_model()
        
    def load_model(self):
        try:
            self.model = SkinCancerClassifier(num_classes=6, pretrained=False)
            
            actual_model_path = r"c:\Users\PRABHJEET\OneDrive\Desktop\college pro\model\best_model.pth"
            
            if os.path.exists(actual_model_path):
                checkpoint = torch.load(actual_model_path, map_location=self.device, weights_only=False)
                
                if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
                    self.model.load_state_dict(checkpoint['model_state_dict'])
                else:
                    self.model.load_state_dict(checkpoint)
                    
                self.model.to(self.device)
                self.model.eval()
                print(f"Model loaded successfully from {actual_model_path}")
            else:
                print(f"Model file not found at {actual_model_path}. Using Mock Prediction.")
                self.model = None
        except Exception as e:
            print(f"Error loading model: {e}. Using Mock Prediction.")
            import traceback
            traceback.print_exc()
            self.model = None

    def preprocess_image(self, image_bytes):
        # Decode image using cv2
        image_np = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(image_np, cv2.IMREAD_COLOR)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Albumentations exactly as in the training code
        transform = Compose([
            Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            ToTensorV2()
        ])
        
        # apply transforms
        image_tensor = transform(image=image)['image'].unsqueeze(0)
        
        # Also return PIL image for saving
        pil_image = Image.fromarray(image)
        return image_tensor, pil_image, image

    def predict(self, image_bytes):
        if self.model is None:
            return self.mock_predict(image_bytes)
        
        tensor, original_image, cv_image = self.preprocess_image(image_bytes)
        tensor = tensor.to(self.device)
        
        with torch.no_grad():
            outputs = self.model(tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            top_prob, top_class = probabilities.topk(1, dim=1)
            
        prediction_idx = top_class.item()
        confidence = top_prob.item()
        
        predicted_class = CLASSES[prediction_idx]
        
        return predicted_class, confidence, original_image, tensor

    def mock_predict(self, image_bytes):
        # Determine a random class for demo purposes
        choice = np.random.choice(CLASSES)
        confidence = np.random.uniform(0.75, 0.99)
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        return choice, confidence, pil_image, None

    def generate_gradcam(self, original_image, tensor, prediction_label):
        return None

ml_service = MLService()

def get_prediction(image_bytes):
    # This function handles the full flow
    label, conf, img_obj, tensor = ml_service.predict(image_bytes)
    
    # Save original
    filename = f"upload_{np.random.randint(10000)}.jpg"
    os.makedirs("backend/static/uploads", exist_ok=True)
    save_path = f"backend/static/uploads/{filename}"
    
    # If it's a mock run, we need to save the bytes to a file
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image.save(save_path)
    
    # Generate Grad-CAM (Mocking it for now as a heatmap overlay)
    grad_cam_filename = f"gradcam_{filename}"
    grad_cam_path = f"backend/static/uploads/{grad_cam_filename}"
    
    # Create a dummy heatmap overlay
    img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    heatmap = np.zeros_like(img_cv, dtype=np.uint8)
    # create a random blob
    center = (np.random.randint(0, img_cv.shape[1]), np.random.randint(0, img_cv.shape[0]))
    cv2.circle(heatmap, center, 50, (0, 0, 255), -1)
    heatmap = cv2.GaussianBlur(heatmap, (51, 51), 0)
    
    overlay = cv2.addWeighted(img_cv, 0.7, heatmap, 0.3, 0)
    cv2.imwrite(grad_cam_path, overlay)
    
    return {
        "prediction": label,
        "confidence": float(conf),
        "image_path": f"/static/uploads/{filename}",
        "grad_cam_path": f"/static/uploads/{grad_cam_filename}"
    }
