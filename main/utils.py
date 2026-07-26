import os
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

PROFILE_IMAGE_SIZE = (300, 300)
PROFILE_IMAGE_QUALITY = 85
PROFILE_IMAGE_MIN_QUALITY = 40
PROFILE_IMAGE_MAX_BYTES = 1_000_000


def optimize_profile_image(
    image_field_file,
    size=PROFILE_IMAGE_SIZE,
    quality=PROFILE_IMAGE_QUALITY,
    min_quality=PROFILE_IMAGE_MIN_QUALITY,
    max_bytes=PROFILE_IMAGE_MAX_BYTES,
):
    """Resize + compress an uploaded profile photo into a JPEG under max_bytes.

    Corrects phone-camera EXIF rotation, fits the image within `size`
    preserving aspect ratio (never upscales), flattens transparency onto a
    white background, then re-encodes as JPEG, stepping quality down until
    the result fits under max_bytes.
    """
    image_field_file.seek(0)
    img = Image.open(image_field_file)
    img = ImageOps.exif_transpose(img)

    if img.mode in ('RGBA', 'LA', 'P'):
        img = img.convert('RGBA')
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[-1])
        img = background
    else:
        img = img.convert('RGB')

    img.thumbnail(size, Image.LANCZOS)

    buffer = BytesIO()
    q = quality
    img.save(buffer, format='JPEG', quality=q, optimize=True)
    while buffer.tell() > max_bytes and q > min_quality:
        q -= 5
        buffer.seek(0)
        buffer.truncate()
        img.save(buffer, format='JPEG', quality=q, optimize=True)

    buffer.seek(0)
    base_name = os.path.splitext(os.path.basename(image_field_file.name or 'profile'))[0]
    return ContentFile(buffer.read(), name=f'{base_name}.jpg')
