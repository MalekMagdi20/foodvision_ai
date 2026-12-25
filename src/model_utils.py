from pathlib import Path

import torch
from torch import nn
from torchvision import models
from torchvision.transforms import v2

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "foodvision_model.pth"

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def load_model(path=MODEL_PATH):
    # Rebuild the same ResNet50 as in the training notebook and load the saved weights
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    class_names = checkpoint["class_names"]

    model = models.resnet50(weights=None)
    model.fc = nn.Linear(model.fc.in_features, len(class_names))
    model.load_state_dict(checkpoint["model_state"])
    model.to(device).eval()

    # Same preprocessing as eval_transform in the notebook: Resize(256) -> CenterCrop(224) -> Normalize
    image_size = checkpoint["image_size"]
    resize_size = round(image_size * 256 / 224)
    transform = v2.Compose([
        v2.Resize(resize_size),
        v2.CenterCrop(image_size),
        v2.ToImage(),
        v2.ToDtype(torch.float32, scale=True),
        v2.Normalize(mean=checkpoint["mean"], std=checkpoint["std"]),
    ])

    info = {
        "architecture": checkpoint["architecture"],
        "test_accuracy": checkpoint["test_accuracy"],
        "top5_accuracy": checkpoint.get("top5_accuracy"),
    }
    return model, class_names, transform, info


def predict(model, class_names, transform, image, top_k=3):
    # image: PIL image. Returns [(class_name, probability), ...] with the most likely class first
    batch = transform(image.convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        scores = model(batch)
    probabilities = torch.softmax(scores, dim=1)[0].cpu()
    top_probabilities, top_indices = probabilities.topk(top_k)
    return [(class_names[index], probability) for probability, index in zip(top_probabilities.tolist(), top_indices.tolist())]
