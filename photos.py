"""Product photos (ADM-01 Manage Products).

The photo file goes in Supabase Storage, in the public bucket "product-images".
The database only keeps the link, in products.images:
    [{"url": "https://...supabase.co/storage/v1/object/public/product-images/abc123.jpg", "alt": "..."}]

Needs two lines in .env (see .env.example): SUPABASE_PROJECT_URL and SUPABASE_SECRET_KEY.

    url = photos.upload_photo(request.files["photo"])   # in a form route
    photos.delete_photo(url)
"""
import os
import uuid

from supabase import create_client

BUCKET = "product-images"
MAX_BYTES = 5 * 1024 * 1024  # 5 MB, same limit as the bucket
# Allowed photo types -> the file ending we save them with
ALLOWED_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


class PhotoError(Exception):
    """Something the staff member should see on the form, e.g. "That file is too big"."""


def _project_url():
    return os.environ["SUPABASE_PROJECT_URL"].rstrip("/")


def _bucket():
    client = create_client(_project_url(), os.environ["SUPABASE_SECRET_KEY"])
    return client.storage.from_(BUCKET)


def _public_prefix():
    # Supabase's link format for files in a public bucket
    return f"{_project_url()}/storage/v1/object/public/{BUCKET}/"


def upload_photo(file):
    """Uploads one photo from a form and returns its public link.

    file is what Flask gives for <input type="file">: request.files["photo"].
    Raises PhotoError with a message for the form if the file isn't allowed.
    """
    if file.mimetype not in ALLOWED_TYPES:
        raise PhotoError("Photos must be JPG, PNG or WebP files.")
    data = file.read()
    if len(data) == 0:
        raise PhotoError("That photo file is empty.")
    if len(data) > MAX_BYTES:
        raise PhotoError("Photos can be up to 5 MB each.")

    # A random name, so two photos called "front.jpg" don't overwrite each other
    name = f"{uuid.uuid4().hex}.{ALLOWED_TYPES[file.mimetype]}"
    try:
        _bucket().upload(path=name, file=data, file_options={"content-type": file.mimetype})
    except Exception as error:
        raise PhotoError("The photo could not be uploaded. Try again.") from error
    return _public_prefix() + name


def delete_photo(url):
    """Deletes a photo from storage by its public link. Links from somewhere else are ignored."""
    prefix = _public_prefix()
    if not url.startswith(prefix):
        return
    try:
        _bucket().remove([url[len(prefix):]])
    except Exception:
        pass  # the product change still goes through; the file is just left in the bucket
