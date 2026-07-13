# syntax=docker/dockerfile:1
FROM rockylinux:9.2

# Environment variables 
ENV MAMBA_ROOT_PREFIX="/opt/micromamba"
ENV PATH="$MAMBA_ROOT_PREFIX/bin:$PATH"
ENV LC_ALL="C"

# install linux packages with yum
RUN yum -y update
RUN yum -y install bzip2 gcc gcc-c++ make zlib-devel git which

# install laser - super long download 
RUN curl -fL --retry 5 --retry-delay 10 \
    http://csg.sph.umich.edu/chaolong/LASER/LASER-2.04.tar.gz | tar xz

# install github packages 
RUN git clone https://github.com/e-jorsboe/fastNGSadmix.git && \
    cd fastNGSadmix && \
    make

# install micromamba / conda packages 
RUN curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xvj bin/micromamba
RUN micromamba install \
    -y --prefix ${MAMBA_ROOT_PREFIX} \
    -c conda-forge \
    -c bioconda \
    python \
    r-base \
    samtools \
    bcftools \
    plink2=2.00a2.3 \
    glimpse-bio=1 \
    cellsnp-lite \
    r-tidyverse \
    r-argparse \
    pandas \
    pytest

RUN micromamba clean --all --yes

# pip install hf; note: using pip for separate dependencies to the micromamba env
RUN pip install "huggingface_hub>=0.34"

# copy scancestry scripts into the docker image
RUN mkdir scancestry
COPY scripts scancestry/scripts
RUN chmod +x scancestry/scripts/* && \
    ln -s /scancestry/scripts/scancestry.sh /usr/local/bin/scancestry
