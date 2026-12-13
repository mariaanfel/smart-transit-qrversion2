# Get Docker CLI from the official Docker image
FROM docker:cli AS docker

# Use Jenkins with Java 21
FROM jenkins/jenkins:lts-jdk21

# Switch to root to install required tools
USER root

# Install Python and its virtual environment support
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-venv && \
    rm -rf /var/lib/apt/lists/*

# Copy Docker CLI into Jenkins
COPY --from=docker /usr/local/bin/docker /usr/local/bin/docker

# Copy Docker Compose plugin into Jenkins
COPY --from=docker /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose

# Install kubectl
RUN curl -fsSLo /usr/local/bin/kubectl "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" && chmod +x /usr/local/bin/kubectl

# Return to Jenkins user
USER jenkins