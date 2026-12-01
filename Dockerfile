FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "mcp>=2.0"
COPY server.py ./
COPY data ./data
ENV MCP_TRANSPORT=http
# Most hosts set PORT themselves; 8080 is the default used by server.py
ENV PORT=8080
EXPOSE 8080
CMD ["python", "server.py"]
