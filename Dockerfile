# Small, non-root image that runs the scanner
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY sentinel/ sentinel/

# Run as a normal user, not root
RUN useradd --create-home scanner
USER scanner

ENTRYPOINT ["python", "-m", "sentinel.cli"]
CMD ["--region", "us-east-1"]
