import os
import sys
import argparse
import torch
from PIL import Image

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.inference.predictor import Predictor
from src.utils.config import load_config


def main(args):
    config = load_config(args.config)
    
    class_names = args.classes.split(',') if args.classes else None
    
    if class_names is None:
        import json
        model_dir = os.path.dirname(args.model_path)
        class_file_candidates = [
            os.path.join(model_dir, 'classes.json'),
            os.path.join(os.path.dirname(model_dir), 'classes.json')
        ]
        for class_file in class_file_candidates:
            if os.path.exists(class_file):
                with open(class_file, 'r', encoding='utf-8') as f:
                    class_names = json.load(f)
                break
        if class_names is None:
            raise ValueError("Please provide class names via --classes argument")
    
    print(f"Loading model from {args.model_path}...")
    predictor = Predictor(
        model_path=args.model_path,
        class_names=class_names,
        image_size=config.data.image_size,
        dataset_name=config.data.dataset
    )
    
    if args.image:
        print(f"\nPredicting image: {args.image}")
        pred_class, pred_idx, confidence, inference_time = predictor.predict(args.image)
        
        print(f"\nResults:")
        print(f"  Predicted class: {pred_class}")
        print(f"  Class index: {pred_idx}")
        print(f"  Confidence: {confidence:.4f}")
        print(f"  Inference time: {inference_time*1000:.2f} ms")
        
        if args.top_k > 0:
            print(f"\nTop-{args.top_k} predictions:")
            top_k = predictor.get_top_k_predictions(args.image, k=args.top_k)
            for i, (cls, prob) in enumerate(top_k, 1):
                print(f"  {i}. {cls}: {prob:.4f}")
    
    elif args.directory:
        print(f"\nPredicting images in directory: {args.directory}")
        results = predictor.predict_directory(args.directory)
        
        print(f"\nResults for {len(results)} images:")
        for img_name, (pred_class, confidence) in results.items():
            print(f"  {img_name}: {pred_class} ({confidence:.4f})")
    
    else:
        print("Please provide either --image or --directory argument")
        return
    
    print("\nPrediction completed!")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Predict using MobileNetV2')
    parser.add_argument(
        '--config',
        type=str,
        default='config/default_config.yaml',
        help='Path to config file'
    )
    parser.add_argument(
        '--model_path',
        type=str,
        required=True,
        help='Path to model checkpoint'
    )
    parser.add_argument(
        '--image',
        type=str,
        default=None,
        help='Path to image file'
    )
    parser.add_argument(
        '--directory',
        type=str,
        default=None,
        help='Path to directory of images'
    )
    parser.add_argument(
        '--classes',
        type=str,
        default=None,
        help='Comma-separated class names'
    )
    parser.add_argument(
        '--top_k',
        type=int,
        default=5,
        help='Show top-k predictions'
    )
    
    args = parser.parse_args()
    main(args)
