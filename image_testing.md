# Image Integration Testing Rules

- Use base64-encoded images for all recognition tests and requests.
- Accepted formats: JPEG, PNG, and WEBP only.
- Do not upload blank, solid-color, or uniform-variance images.
- Every test image must contain real visual features such as objects, edges, textures, or shadows.
- If an image is not PNG, JPEG, or WEBP, transcode it before upload and re-detect the MIME type.
- If an image is animated, use its first frame only.
- Resize large images to reasonable bounds before upload.