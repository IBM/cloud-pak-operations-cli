FROM python:3.12
COPY requirements.txt /root
RUN pip install --require-hashes --requirement /root/requirements.txt
COPY dist/*.whl /root
RUN pip install --no-deps /root/*.whl
RUN useradd --create-home --gid 0 --no-log-init cpo
# https://docs.openshift.com/container-platform/latest/openshift_images/create-images.html#use-uid_create-images
RUN chmod g=u /home/cpo
ENV HOME=/home/cpo
WORKDIR /home/cpo
USER cpo
