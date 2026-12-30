# Technical Interview Questions & Answers

## AI / ML & Computer Vision
1. **Why does `image_pipeline.py` keep `[0, 255]` float32 for EfficientNetB0 but divide by `255.0` for your baseline CNN?**
   Keras's `EfficientNetB0` includes an internal `Rescaling` layer. Dividing by `255` beforehand double-scales inputs down to `[0, 0.0039]` and breaks transfer learning. Sharing one preprocessing module prevents training–serving skew.
2. **Why keep `BatchNormalization` layers frozen during Stage 2 fine-tuning?**
   Unfreezing BatchNorm with small batch sizes causes noisy batch mean/variance updates that corrupt pre-trained feature scaling. Keeping BatchNorm frozen preserves stable ImageNet statistics while convolutional weights adapt.
3. **Why did you use `StratifiedGroupKFold` instead of `train_test_split`?**
   `StratifiedGroupKFold` preserves 5-class proportions across folds while ensuring duplicate/near-duplicate `dHash` groups never split between Train and Test.
4. **How do you measure quality before running inference?**
   `assess_image_quality()` checks resolution, brightness, contrast standard deviation, and Laplacian variance (sharpness). Pitch-black, washed-out, tiny, or severely blurred frames fail (`422`) before reaching TensorFlow.

## Backend, Security & Full-Stack
5. **Why `FastAPI` + `Pydantic` + `SQLAlchemy`?**
   FastAPI gives async-ready REST performance, automatic OpenAPI/Swagger docs, and strict request/response type validation via Pydantic. SQLAlchemy ORM prevents SQL injection and manages connection pooling (`pool_pre_ping=True`).
6. **How are passwords and JWTs handled?**
   Passwords are hashed one-way with salted `bcrypt` (`pwdlib`). Login issues a signed HS256 JWT (`PyJWT`); protected endpoints decode it via `get_current_user`, and admin routes enforce RBAC via `require_admin` (`403 Forbidden`).
7. **Why do you save uploaded files with UUID names and serve them via FastAPI endpoints?**
   UUID filenames prevent path-traversal attacks and filename collisions. Serving via authenticated endpoints prevents unauthenticated public access to screening images.
8. **How do you handle missing model weights cleanly?**
   `ModelManager` checks `MODEL_PATH` and raises `503 Service Unavailable` with clear guidance instead of crashing or returning fake predictions.
