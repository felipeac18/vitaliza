FROM python:3.12-slim
# LightGBM precisa do runtime OpenMP (libgomp1), que a imagem slim não traz
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH" HOME=/home/user
WORKDIR /home/user/app
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=user . .
EXPOSE 7860
CMD ["marimo", "run", "app.py", "--host", "0.0.0.0", "--port", "7860", "--headless", "--no-token"]
