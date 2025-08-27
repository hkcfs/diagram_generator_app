# Use an official Python runtime as a parent image
FROM python:3.9-slim

# Set the working directory in the container
WORKDIR /usr/src/app

# Copy the requirements file first, to leverage Docker cache for dependencies
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code from the local 'app' directory
# into the WORKDIR (/usr/src/app) in the container.
# This means main.py will be at /usr/src/app/main.py,
# templates/ at /usr/src/app/templates/, static/ at /usr/src/app/static/, etc.
COPY ./app .

# Make port 5000 available
EXPOSE 5000

# Define environment variables
ENV FLASK_APP=main.py
ENV FLASK_RUN_HOST=0.0.0.0
# For production-like behavior within compose, set FLASK_DEBUG=0
# This can also be set in docker-compose.yml
# ENV FLASK_DEBUG=0

# Run main.py when the container launches using Flask's development server
CMD ["flask", "run"]