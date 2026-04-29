import os
import sys
import argparse
import json
import torch

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.models.mobilenetv2 import mobilenetv2
from src.data.dataset import create_data_loaders
from src.evaluation.evaluator import Evaluator
from src.utils.config import load_config
from src.utils.logger import setup_logger


def main(args):
    config = load_config(args.config)
    
    save_dir = os.path.join(config.output.save_dir, config.output.experiment_name)
    os.makedirs(save_dir, exist_ok=True)
    
    logger = setup_logger(
        log_dir=os.path.join(save_dir, 'logs'),
        name='evaluate'
    )
    
    logger.info(f"Loading model from {args.model_path}")
    
    checkpoint = torch.load(args.model_path, map_location='cpu')
    
    saved_config = checkpoint.get('config', {}) if isinstance(checkpoint, dict) else {}
    model_config = saved_config.get('model', {})
    num_classes = model_config.get('num_classes', config.model.num_classes)
    width_mult = model_config.get('width_mult', config.model.width_mult)
    dropout_rate = model_config.get('dropout_rate', config.model.dropout_rate)
    
    model = mobilenetv2(
        num_classes=num_classes,
        width_mult=width_mult,
        dropout_rate=dropout_rate
    )
    
    if 'model_state_dict' in checkpoint:
        model.load_state_dict(checkpoint['model_state_dict'])
    else:
        model.load_state_dict(checkpoint)
    
    logger.info("Creating data loaders...")
    _, _, test_loader, class_names = create_data_loaders(
        data_dir=config.data.data_dir,
        batch_size=config.data.batch_size,
        num_workers=config.data.num_workers,
        image_size=config.data.image_size,
        augmentation_config=config.augmentation.__dict__,
        dataset_name=config.data.dataset,
        val_ratio=config.data.val_ratio,
        seed=config.data.seed,
        download=config.data.download,
        max_train_samples=config.data.max_train_samples,
        max_val_samples=config.data.max_val_samples,
        max_test_samples=config.data.max_test_samples
    )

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

    logger.info(f"Number of classes: {len(class_names)}")
    logger.info(f"Test samples: {len(test_loader.dataset)}")
    
    logger.info("Initializing evaluator...")
    evaluator = Evaluator(
        model=model,
        test_loader=test_loader,
        class_names=class_names,
        logger=logger,
        dataset_name=config.data.dataset
    )
    
    logger.info("Running evaluation...")
    metrics = evaluator.evaluate()
    
    logger.info("Generating visualizations...")
    evaluator.plot_confusion_matrix(
        save_path=os.path.join(save_dir, 'confusion_matrix.png')
    )
    
    evaluator.plot_per_class_accuracy(
        save_path=os.path.join(save_dir, 'per_class_accuracy.png')
    )

    evaluator.plot_metrics_summary(
        metrics=metrics,
        save_path=os.path.join(save_dir, 'metrics_summary.png')
    )

    evaluator.plot_prediction_examples(
        save_path=os.path.join(save_dir, 'prediction_examples.png')
    )

    evaluator.plot_misclassified_examples(
        save_path=os.path.join(save_dir, 'misclassified_examples.png')
    )
    
    evaluator.generate_report(
        save_path=os.path.join(save_dir, 'classification_report.txt')
    )
    
    flops_info = evaluator.compute_flops(
        input_size=(3, config.data.image_size, config.data.image_size)
    )
    if flops_info:
        logger.info(f"FLOPs: {flops_info['flops_formatted']}")
        logger.info(f"Params: {flops_info['params_formatted']}")
        metrics['flops'] = flops_info['flops']
        metrics['flops_formatted'] = flops_info['flops_formatted']
        metrics['params_formatted'] = flops_info['params_formatted']

    metrics_path = os.path.join(save_dir, 'metrics.json')
    with open(metrics_path, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    logger.info(f"Metrics JSON saved to {metrics_path}")
    
    logger.info("Evaluation completed!")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Evaluate MobileNetV2')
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
    
    args = parser.parse_args()
    main(args)
