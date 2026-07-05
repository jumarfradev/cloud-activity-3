"""Persistence (ORM) definitions for the files app.

``owner_id`` stores the *integer external identifier* of the owning user. It is
deliberately a plain integer rather than a cross-app ForeignKey: the files
service must not depend on the authentication service's schema (microservice
boundary). Ownership is established by validating the token against the auth
service, which returns that external_id.

The binary content itself is never stored here — only its path on the object/
file store. Keeping large blobs out of the relational database is a design rule
stressed in class (content will move to S3/MinIO later).
"""

from tortoise import fields, models


class File(models.Model):
    id = fields.IntField(pk=True)
    filename = fields.CharField(max_length=255)
    description = fields.TextField(null=True)
    owner_id = fields.IntField(index=True)
    content_path = fields.CharField(max_length=512, null=True)
    content_type = fields.CharField(max_length=128, null=True)

    class Meta:
        table = "files"
