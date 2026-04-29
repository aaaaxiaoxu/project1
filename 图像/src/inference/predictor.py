import torch
import torch.nn as nn
from torchvision import transforms
from PIL import Image
import numpy as np
import os
import time
from typing import List, Optional, Tuple, Dict, Union
from pathlib import Path

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.models.mobilenetv2 import MobileNetV2
from src.data.dataset import get_val_transforms


class Predictor:
    def __init__(
        self,
        model_path: str,
        class_names: List[str],
        device: Optional[torch.device] = None,
        image_size: int = 224,
        dataset_name: str = 'cifar10'
    ):
        self.model_path = model_path
        self.class_names = class_names
        self.device = device or torch.device(
            'cuda' if torch.cuda.is_available()
            else 'mps' if torch.backends.mps.is_available()
            else 'cpu'
        )
        self.image_size = image_size
        self.dataset_name = dataset_name
        
        self.transform = get_val_transforms(image_size, dataset_name)
        
        self.model = self._load_model()
        self.model.eval()
    
    def _load_model(self) -> nn.Module:
        checkpoint = torch.load(self.model_path, map_location=self.device)
        
        if 'model_state_dict' in checkpoint:
            state_dict = checkpoint['model_state_dict']
            model_config = checkpoint.get('config', {}).get('model', {})
            num_classes = model_config.get('num_classes', len(self.class_names))
            width_mult = model_config.get('width_mult', 1.0)
            dropout_rate = model_config.get('dropout_rate', 0.2)
        else:
            state_dict = checkpoint
            num_classes = len(self.class_names)
            width_mult = 1.0
            dropout_rate = 0.2
        
        model = MobileNetV2(
            num_classes=num_classes,
            width_mult=width_mult,
            dropout_rate=dropout_rate
        )
        model.load_state_dict(state_dict)
        model.to(self.device)
        
        return model
    
    def preprocess(self, image: Union[str, Image.Image, np.ndarray]) -> torch.Tensor:
        if isinstance(image, str):
            image = Image.open(image).convert('RGB')
        elif isinstance(image, np.ndarray):
            image = Image.fromarray(image).convert('RGB')
        
        image = self.transform(image)
        image = image.unsqueeze(0)
        
        return image
    
    @torch.no_grad()
    def predict(
        self,
        image: Union[str, Image.Image, np.ndarray],
        return_probabilities: bool = False
    ) -> Union[Tuple[str, int], Tuple[str, int, np.ndarray]]:
        image_tensor = self.preprocess(image).to(self.device)
        
        start_time = time.time()
        outputs = self.model(image_tensor)
        inference_time = time.time() - start_time
        
        probs = torch.softmax(outputs, dim=1)
        confidence, predicted = probs.max(1)
        
        pred_idx = predicted.item()
        pred_class = self.class_names[pred_idx]
        confidence_value = confidence.item()
        
        if return_probabilities:
            return pred_class, pred_idx, probs.cpu().numpy()[0], inference_time
        
        return pred_class, pred_idx, confidence_value, inference_time
    
    @torch.no_grad()
    def predict_batch(
        self,
        images: List[Union[str, Image.Image, np.ndarray]]
    ) -> List[Tuple[str, int, float]]:
        results = []
        
        for image in images:
            pred_class, pred_idx, confidence, _ = self.predict(image)
            results.append((pred_class, pred_idx, confidence))
        
        return results
    
    @torch.no_grad()
    def get_top_k_predictions(
        self,
        image: Union[str, Image.Image, np.ndarray],
        k: int = 5
    ) -> List[Tuple[str, float]]:
        image_tensor = self.preprocess(image).to(self.device)
        
        outputs = self.model(image_tensor)
        probs = torch.softmax(outputs, dim=1)
        
        top_k_probs, top_k_indices = probs.topk(k, dim=1)
        
        top_k_probs = top_k_probs.cpu().numpy()[0]
        top_k_indices = top_k_indices.cpu().numpy()[0]
        
        results = []
        for idx, prob in zip(top_k_indices, top_k_probs):
            results.append((self.class_names[idx], prob))
        
        return results
    
    def predict_directory(
        self,
        directory: str,
        extensions: Tuple[str] = ('.jpg', '.jpeg', '.png', '.bmp', '.gif')
    ) -> Dict[str, Tuple[str, float]]:
        directory = Path(directory)
        results = {}
        
        image_files = []
        for ext in extensions:
            image_files.extend(directory.glob(f'*{ext}'))
            image_files.extend(directory.glob(f'*{ext.upper()}'))
        
        for image_path in image_files:
            try:
                pred_class, _, confidence, _ = self.predict(str(image_path))
                results[image_path.name] = (pred_class, confidence)
            except Exception as e:
                print(f"Error processing {image_path}: {e}")
        
        return results
    
    def get_model_info(self) -> Dict[str, int]:
        total_params = sum(p.numel() for p in self.model.parameters())
        trainable_params = sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        
        return {
            'total_parameters': total_params,
            'trainable_parameters': trainable_params,
            'num_classes': len(self.class_names),
            'device': str(self.device)
        }


def create_predictor(
    model_path: str,
    class_names: List[str],
    device: Optional[str] = None,
    image_size: int = 224,
    dataset_name: str = 'cifar10'
) -> Predictor:
    if device:
        device = torch.device(device)
    
    return Predictor(
        model_path=model_path,
        class_names=class_names,
        device=device,
        image_size=image_size,
        dataset_name=dataset_name
    )
