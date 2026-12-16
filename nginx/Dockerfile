FROM nginx:alpine

RUN mkdir -p /tmp/spendwise-nginx/body /tmp/spendwise-nginx/proxy /tmp/spendwise-nginx/fastcgi /tmp/spendwise-nginx/uwsgi /tmp/spendwise-nginx/scgi \
    && chown -R nginx:nginx /tmp/spendwise-nginx

COPY frontend/ /usr/share/nginx/html/

COPY nginx/nginx.conf /etc/nginx/nginx.conf

EXPOSE 8080