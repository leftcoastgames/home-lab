FROM alpine:3.18
RUN apk add --no-cache dovecot
COPY dovecot/dovecot.conf /etc/dovecot/dovecot.conf
COPY dovecot/users /etc/dovecot/users
CMD ["dovecot", "-F"]

