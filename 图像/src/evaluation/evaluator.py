import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from tqdm import tqdm
import numpy as np
import os
import time
from typing import List, Dict, Optional, Tuple
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, classification_report, confusion_matrix
)

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.utils.logger import Logger, setup_logger
from src.utils.visualization import (
    plot_confusion_matrix,
    plot_per_class_accuracy,
    plot_metrics_summary,
    visualize_predictions
)
from src.training.optimizer import count_parameters


NORMALIZATION_STATS = {
    'cifar10': ([0.4914, 0.4822, 0.4465], [0.2470, 0.2435, 0.2616]),
    'custom': ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
}


class Evaluator:
    def __init__(
        self,
        model: nn.Module,
        test_loader: DataLoader,
        class_names: List[str],
        device: Optional[torch.device] = None,
        logger: Optional[Logger] = None,
        dataset_name: str = 'cifar10'
    ):
        self.model = model
        self.test_loader = test_loader
        self.class_names = class_names
        self.device = device or torch.device(
            'cuda' if torch.cuda.is_available()
            else 'mps' if torch.backends.mps.is_available()
            else 'cpu'
        )
        self.logger = logger or setup_logger()
        self.dataset_name = dataset_name.lower()
        
        self.model.to(self.device)
        self.model.eval()
        
        self.y_true: List[int] = []
        self.y_pred: List[int] = []
        self.y_probs: np.ndarray = None
        self.inference_times: List[float] = []
        self.sample_images: List[torch.Tensor] = []
        self.sample_true: List[int] = []
        self.sample_pred: List[int] = []
        self.misclassified_images: List[torch.Tensor] = []
        self.misclassified_true: List[int] = []
        self.misclassified_pred: List[int] = []
        self.max_visual_samples = 96
    
    @torch.no_grad()
    def evaluate(self) -> Dict[str, float]:
        self.logger.info("Starting evaluation...")
        
        self.y_true = []
        self.y_pred = []
        self.inference_times = []
        self.sample_images = []
        self.sample_true = []
        self.sample_pred = []
        self.misclassified_images = []
        self.misclassified_true = []
        self.misclassified_pred = []
        all_probs = []
        
        for images, targets in tqdm(
            self.test_loader,
            desc='Evaluating',
            disable=not sys.stderr.isatty()
        ):
            images = images.to(self.device)
            targets = targets.to(self.device)
            
            self._synchronize_device()
            start_time = time.time()
            outputs = self.model(images)
            self._synchronize_device()
            inference_time = time.time() - start_time
            
            probs = torch.softmax(outputs, dim=1)
            _, predicted = outputs.max(1)
            
            self.y_true.extend(targets.cpu().numpy())
            self.y_pred.extend(predicted.cpu().numpy())
            all_probs.append(probs.cpu().numpy())
            self.inference_times.extend([inference_time / images.size(0)] * images.size(0))
            self._collect_visual_samples(images, targets, predicted)
        
        self.y_probs = np.concatenate(all_probs, axis=0)
        
        metrics = self.compute_metrics(np.array(self.y_true), np.array(self.y_pred))
        
        self._log_metrics(metrics)
        
        return metrics

    def _synchronize_device(self):
        if self.device.type == 'cuda':
            torch.cuda.synchronize(self.device)
        elif self.device.type == 'mps' and hasattr(torch, 'mps'):
            torch.mps.synchronize()

    def _collect_visual_samples(
        self,
        images: torch.Tensor,
        targets: torch.Tensor,
        predicted: torch.Tensor
    ):
        images_cpu = images.detach().cpu()
        targets_cpu = targets.detach().cpu()
        predicted_cpu = predicted.detach().cpu()

        for image, target, pred in zip(images_cpu, targets_cpu, predicted_cpu):
            true_idx = int(target.item())
            pred_idx = int(pred.item())

            if len(self.sample_images) < self.max_visual_samples:
                self.sample_images.append(image)
                self.sample_true.append(true_idx)
                self.sample_pred.append(pred_idx)

            if true_idx != pred_idx and len(self.misclassified_images) < self.max_visual_samples:
                self.misclassified_images.append(image)
                self.misclassified_true.append(true_idx)
                self.misclassified_pred.append(pred_idx)
    
    def compute_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> Dict[str, float]:
        accuracy = accuracy_score(y_true, y_pred) * 100
        precision = precision_score(y_true, y_pred, average='macro', zero_division=0) * 100
        recall = recall_score(y_true, y_pred, average='macro', zero_division=0) * 100
        f1 = f1_score(y_true, y_pred, average='macro', zero_division=0) * 100
        
        per_class_accuracy = {}
        for i, class_name in enumerate(self.class_names):
            mask = y_true == i
            if mask.sum() > 0:
                class_acc = (y_pred[mask] == i).mean() * 100
                per_class_accuracy[class_name] = class_acc
        
        avg_inference_time = np.mean(self.inference_times) * 1000
        params_info = count_parameters(self.model)
        
        metrics = {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'per_class_accuracy': per_class_accuracy,
            'avg_inference_time_ms': avg_inference_time,
            'total_parameters': params_info['total'],
            'trainable_parameters': params_info['trainable']
        }
        
        return metrics
    
    def _log_metrics(self, metrics: Dict[str, float]):
        self.logger.info("=" * 50)
        self.logger.info("Evaluation Results:")
        self.logger.info("=" * 50)
        self.logger.info(f"Overall Accuracy: {metrics['accuracy']:.2f}%")
        self.logger.info(f"Precision (Macro): {metrics['precision']:.2f}%")
        self.logger.info(f"Recall (Macro): {metrics['recall']:.2f}%")
        self.logger.info(f"F1-Score (Macro): {metrics['f1_score']:.2f}%")
        self.logger.info(f"Average Inference Time: {metrics['avg_inference_time_ms']:.2f} ms")
        self.logger.info(f"Total Parameters: {metrics['total_parameters']:,}")
        self.logger.info("=" * 50)
        
        self.logger.info("\nPer-Class Accuracy:")
        for class_name, acc in metrics['per_class_accuracy'].items():
            self.logger.info(f"  {class_name}: {acc:.2f}%")
    
    def plot_confusion_matrix(self, save_path: str, normalize: bool = True):
        if len(self.y_true) == 0 or len(self.y_pred) == 0:
            self.logger.warning("No predictions available. Run evaluate() first.")
            return
        
        plot_confusion_matrix(
            np.array(self.y_true),
            np.array(self.y_pred),
            self.class_names,
            save_path,
            normalize=normalize
        )
        self.logger.info(f"Confusion matrix saved to {save_path}")
    
    def plot_per_class_accuracy(self, save_path: str):
        if len(self.y_true) == 0 or len(self.y_pred) == 0:
            self.logger.warning("No predictions available. Run evaluate() first.")
            return
        
        metrics = self.compute_metrics(np.array(self.y_true), np.array(self.y_pred))
        plot_per_class_accuracy(metrics['per_class_accuracy'], save_path)
        self.logger.info(f"Per-class accuracy plot saved to {save_path}")

    def plot_metrics_summary(self, metrics: Dict[str, float], save_path: str):
        plot_metrics_summary(metrics, save_path)
        self.logger.info(f"Metrics summary plot saved to {save_path}")

    def plot_prediction_examples(self, save_path: str, num_images: int = 25):
        if len(self.sample_images) == 0:
            self.logger.warning("No prediction samples available. Run evaluate() first.")
            return

        mean, std = NORMALIZATION_STATS.get(
            self.dataset_name,
            NORMALIZATION_STATS['custom']
        )
        visualize_predictions(
            torch.stack(self.sample_images),
            self.sample_true,
            self.sample_pred,
            self.class_names,
            save_path,
            num_images=num_images,
            mean=mean,
            std=std,
            title='Prediction Examples'
        )
        self.logger.info(f"Prediction examples saved to {save_path}")

    def plot_misclassified_examples(self, save_path: str, num_images: int = 25):
        if len(self.misclassified_images) == 0:
            self.logger.warning("No misclassified samples available.")
            return

        mean, std = NORMALIZATION_STATS.get(
            self.dataset_name,
            NORMALIZATION_STATS['custom']
        )
        visualize_predictions(
            torch.stack(self.misclassified_images),
            self.misclassified_true,
            self.misclassified_pred,
            self.class_names,
            save_path,
            num_images=num_images,
            mean=mean,
            std=std,
            title='Misclassified Examples'
        )
        self.logger.info(f"Misclassified examples saved to {save_path}")
    
    def generate_report(self, save_path: str):
        if len(self.y_true) == 0 or len(self.y_pred) == 0:
            self.logger.warning("No predictions available. Run evaluate() first.")
            return
        
        report = classification_report(
            np.array(self.y_true),
            np.array(self.y_pred),
            target_names=self.class_names,
            digits=4,
            zero_division=0
        )
        
        with open(save_path, 'w', encoding='utf-8') as f:
            f.write("Classification Report\n")
            f.write("=" * 60 + "\n\n")
            f.write(report)
            f.write("\n\n")
            f.write(f"Total Parameters: {count_parameters(self.model)['total']:,}\n")
            f.write(f"Average Inference Time: {np.mean(self.inference_times) * 1000:.2f} ms\n")
        
        self.logger.info(f"Classification report saved to {save_path}")
    
    def get_misclassified_samples(self) -> List[Tuple[int, int, int]]:
        misclassified = []
        for i, (true, pred) in enumerate(zip(self.y_true, self.y_pred)):
            if true != pred:
                misclassified.append((i, true, pred))
        return misclassified
    
    def compute_flops(self, input_size: Tuple[int, int, int] = (3, 224, 224)) -> Dict[str, float]:
        try:
            from thop import profile, clever_format
            
            dummy_input = torch.randn(1, *input_size).to(self.device)
            flops, params = profile(self.model, inputs=(dummy_input,))
            flops_formatted, params_formatted = clever_format([flops, params], "%.2f")
            
            return {
                'flops': flops,
                'flops_formatted': flops_formatted,
                'params': params,
                'params_formatted': params_formatted
            }
        except ImportError:
            self.logger.warning("thop not installed. Skipping FLOPs computation.")
            return {}
