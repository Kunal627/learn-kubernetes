FROM my-flask-app:vol

#ENV NAME=World
#ENV ENVIRONMENT=development
COPY app.sh /app/app.sh
COPY app_cmdline.sh /app/app_cmdline.sh
COPY app_envvar.sh /app/app_envvar.sh
COPY app_read_file.sh /app/app_read_file.sh
RUN chmod +x /app/app_cmdline.sh
RUN chmod +x /app/app.sh
RUN chmod +x /app/app_envvar.sh
RUN chmod +x /app/app_read_file.sh

ENTRYPOINT ["/app/app_read_file.sh"]
##CMD ["There", "development"]