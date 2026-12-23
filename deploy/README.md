# Rony Studio deployment
Build: docker build -t rony-studio .
Run on a trusted Linux host: docker run --rm --network host -v rony-jobs:/app/studio_jobs -v rony-uploads:/app/studio_uploads -v /absolute/references:/references:ro rony-studio uvicorn studio.server:app --host 127.0.0.1 --port 8000
Install Ollama on the host and pull qwen2.5:7b and qwen2.5vl:7b. The engine uses localhost:11434. Use /references in the studio.
Do not expose this API publicly: it accepts local file paths and has no built-in authentication. Configure an authenticated HTTPS reverse proxy or private VPN before connecting Android. No public deployment has been performed.
Optional masks and stabilization require additional dependencies and validation. First test with a short clip. 
