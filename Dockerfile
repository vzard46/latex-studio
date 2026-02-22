# ── Stage: LaTeX Studio production image ──────────────────────────────────────
FROM python:3.11-slim

# Install pdflatex + common LaTeX packages
# texlive-latex-recommended covers article, amsmath, geometry, hyperref, etc.
# texlive-fonts-recommended covers standard fonts
RUN apt-get update && apt-get install -y --no-install-recommends \
    texlive-latex-base \
    texlive-latex-recommended \
    texlive-fonts-recommended \
    texlive-latex-extra \
    texlive-science \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app source
COPY . .

# Ensure build output directory exists
RUN mkdir -p resumes

# Expose port (Railway injects $PORT at runtime)
EXPOSE 8080

# Run with gunicorn — 2 workers, bind to $PORT
CMD gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --timeout 120 app:app
