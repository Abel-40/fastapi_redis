FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1

WORKDIR /FASTAPI_REDIS_PROJECT

COPY requirement.txt .

RUN pip install --upgrade pip \
  && pip install --no-cache-dir -r requirement.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
