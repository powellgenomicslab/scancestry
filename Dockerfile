# syntax=docker/dockerfile:1
FROM rockylinux:9.2

# Environment variables 
ENV MAMBA_ROOT_PREFIX=/opt/micromamba
ENV PATH="$MAMBA_ROOT_PREFIX/bin:$PATH"

# install linux packages with yum
RUN yum -y update
RUN yum -y install bzip2 gcc gcc-c++ make zlib-devel git

# install micromamba / conda packages 
RUN curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xvj bin/micromamba
RUN micromamba install \
    -y --prefix ${MAMBA_ROOT_PREFIX} \
    -c conda-forge \
    -c bioconda \
    python \
    R \
    samtools \
    bcftools \
    plink2 \
    glimpse-bio=1 \
    cellsnp-lite \
    r-tidyverse \
    r-argparse \
    pandas

RUN micromamba clean --all --yes

RUN curl -Ls http://csg.sph.umich.edu/chaolong/LASER/LASER-2.04.tar.gz | tar xvz

# install github packages 
RUN git clone https://github.com/e-jorsboe/fastNGSadmix.git && \
    cd fastNGSadmix && \
    make

# copy scancestry scripts into the docker image
RUN mkdir scancestry
COPY scripts scancestry/scripts
RUN chmod +x scancestry/scripts/*