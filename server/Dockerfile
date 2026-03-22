# Use Python image
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Copy requirements.txt to directory
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy all server code and tools into /app
COPY server.py .
COPY tools ./tools

# Expose Cloud Run port
EXPOSE 8080

# Run the MCP server
CMD ["python", "server.py", "http"]