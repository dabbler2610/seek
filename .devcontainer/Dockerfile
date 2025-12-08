# Use Red Hat UBI 9 as base
FROM redhat/ubi9

# Install required packages and dependencies
RUN dnf update -y && \
    dnf install -y \
    ncurses-devel \
    git \
    sudo \
    wget \
    gcc \
    make \
    zlib-devel \
    bzip2 \
    bzip2-devel \
    sqlite \
    sqlite-devel \
    openssl-devel \
    libffi-devel \
    xz-devel \
    findutils \
    xz \
    tar \
    unzip \
    bash-completion \
    which \
    ca-certificates

# Install Docker CLI (for docker-outside-of-docker via socket)
RUN curl -fsSL https://download.docker.com/linux/static/stable/x86_64/docker-24.0.7.tgz | \
    tar xzvf - --strip 1 -C /usr/local/bin docker/docker && \
    chmod +x /usr/local/bin/docker

# Download and install readline-devel manually
RUN curl -O https://mirror.stream.centos.org/9-stream/AppStream/x86_64/os/Packages/readline-devel-8.1-4.el9.x86_64.rpm && \
    rpm -ivh --nodeps readline-devel-8.1-4.el9.x86_64.rpm && \
    rm readline-devel-8.1-4.el9.x86_64.rpm

# Create non-root user
RUN useradd -m seek-dev && \
    echo "seek-dev ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

# Switch to seek-dev user
USER seek-dev
WORKDIR /home/seek-dev

# Set up pyenv and install latest Python 3.11.x
RUN curl https://pyenv.run | bash && \
    echo 'export PYENV_ROOT="$HOME/.pyenv"' >> ~/.bashrc && \
    echo 'export PATH="$PYENV_ROOT/bin:$PATH"' >> ~/.bashrc && \
    echo 'eval "$(pyenv init --path)"' >> ~/.bashrc && \
    echo 'eval "$(pyenv init -)"' >> ~/.bashrc && \
    export PYENV_ROOT="$HOME/.pyenv" && \
    export PATH="$PYENV_ROOT/bin:$PATH" && \
    eval "$(pyenv init --path)" && \
    eval "$(pyenv init -)" && \
    pyenv install -s 3.10 && \
    pyenv global 3.10

# Set up nvm and install latest Node.js 22.x
RUN curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash && \
    echo 'export NVM_DIR="$HOME/.nvm"' >> ~/.bashrc && \
    echo '[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"' >> ~/.bashrc && \
    echo '[ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion"' >> ~/.bashrc && \
    export NVM_DIR="$HOME/.nvm" && \
    [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh" && \
    nvm install 22 && \
    nvm use 22 && \
    nvm alias default 22

RUN source ~/.bashrc && \
    curl -sSL https://install.python-poetry.org | python - --version 2.2.1 && \
    poetry completions bash >> ~/.bash_completion && \
    source ~/.bash_completion

# Create workspace folder
RUN mkdir -p /home/seek-dev/seek