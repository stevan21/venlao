from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_SIDE = 1600


def optimize_image(f, max_side=MAX_SIDE):
    """Redresse (EXIF), réduit et convertit en JPEG une photo envoyée.

    Renvoie (fichier, largeur, hauteur). Les photos de téléphone font souvent
    plusieurs Mo : on les ramène à quelques centaines de Ko pour les connexions mobiles.
    """
    f.seek(0)
    img = Image.open(f)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, "white")
        bg.paste(img, mask=img.getchannel("A"))
        img = bg
    elif img.mode != "RGB":
        img = img.convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = BytesIO()
    img.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    name = (Path(getattr(f, "name", "photo")).stem or "photo")[:40] + ".jpg"
    return ContentFile(buf.getvalue(), name=name), img.width, img.height
