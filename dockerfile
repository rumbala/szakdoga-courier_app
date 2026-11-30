FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /djangoproject

# GIS rendszerkönyvtárak
RUN apt-get update && apt-get install -y --no-install-recommends \
    binutils \
	build-essential \
    gdal-bin \
    libgdal-dev \
    libgeos-dev \
    libproj-dev \
    && rm -rf /var/lib/apt/lists/*

# Python csomagok
COPY database/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# A rendszer GDAL verziójával egyező Python binding
RUN pip install --no-cache-dir "GDAL==$(gdal-config --version)"

COPY . .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
