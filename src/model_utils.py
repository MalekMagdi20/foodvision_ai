from pathlib import Path

import torch
from torch import nn
from torchvision import models
from torchvision.transforms import v2

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "foodvision_model.pth"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def load_model(path=MODEL_PATH):
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    class_names = checkpoint["class_names"]

    model = models.resnet50(weights=None)
    model.fc = nn.Linear(model.fc.in_features, len(class_names))
    model.load_state_dict(checkpoint["model_state"])
    model.to(DEVICE).eval()

    image_size = checkpoint["image_size"]
    transform = v2.Compose([
        v2.Resize(round(image_size * 256 / 224)),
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


@torch.inference_mode()
def predict(model, class_names, transform, image, top_k=3):
    batch = transform(image.convert("RGB")).unsqueeze(0).to(DEVICE)
    probs = torch.softmax(model(batch), dim=1)[0].cpu()
    top_probs, top_indices = probs.topk(top_k)
    return [(class_names[i], p) for p, i in zip(top_probs.tolist(), top_indices.tolist())]
