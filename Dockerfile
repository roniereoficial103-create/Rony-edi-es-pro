FROM node:22-bookworm
RUN apt-get update && apt-get install -y python3 python3-venv ffmpeg libnss3 libatk1.0-0 libatk-bridge2.0-0 libgbm1 libasound2 libxcomposite1 libxdamage1 libxrandr2 libxkbcommon0 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt -r requirements-studio.txt -r requirements-drive.txt
ENV PATH="/opt/venv/bin:$PATH"
RUN cd remotion && npm install --no-audit --no-fund
EXPOSE 8000
CMD ["uvicorn","studio.server:app","--host","0.0.0.0","--port","8000"]
