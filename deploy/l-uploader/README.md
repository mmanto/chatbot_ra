# Publicación de chatbot_ra con l-uploader

El stack corre en el VPS de l-uploader (`mmanto@89.116.111.245`) y comparte la
red externa `luploader_internal` con `luploader_caddy`. No se publican puertos
en el host.

## Entradas en l-uploader

`l-uploader/caddy_templates/proxy_hosts.json`:

```json
"chra.elatech.io": {
  "upstream": "http://chatbot_ra-web:3000",
  "host": "chra.elatech.io",
  "origin": "https://chra.elatech.io"
},
"apichra.elatech.io": {
  "upstream": "http://chatbot_ra-api:8000",
  "host": "apichra.elatech.io"
}
```

Después de cambiar el JSON, l-uploader debe regenerar y recargar el Caddyfile:

```bash
ssh mmanto@89.116.111.245
cd /opt/l-uploader && sudo docker compose restart backend
```

## Deploy

```bash
./deploy/l-uploader/deploy.sh
```

El script:

1. copia el repo a `/opt/chatbot_ra` (sin `.git`, `node_modules` ni `.next`);
2. crea `.env` con secretos aleatorios si no existe;
3. levanta `db` + `api` + `web` con la red `luploader_internal`;
4. deja la contraseña del operador en `/opt/chatbot_ra/.operator-password`.

El operador se siembra con `OPERATOR_EMAIL` (por defecto
`operador@elatech.io`). Para cambiar la contraseña, borrar `.env` y
`.operator-password` no alcanza: el usuario ya existe en la base. Actualizar
`OPERATOR_PASSWORD`, borrar la fila de `users` y reiniciar `api`, o cambiar el
hash directamente en PostgreSQL.

## DNS y TLS

`chra.elatech.io` y `apichra.elatech.io` deben apuntar al VPS de l-uploader
(`89.116.111.245`), proxied en Cloudflare y con SSL/TLS **Flexible**: el origen
Caddy habla HTTP y Cloudflare termina TLS.

## Verificación

Desde el VPS, sin depender del DNS público:

```bash
curl -H 'Host: chra.elatech.io' http://127.0.0.1/
curl -H 'Host: apichra.elatech.io' http://127.0.0.1/api/health
```

El segundo debe devolver `{"status":"ok"}`. El chat público queda en
`https://chra.elatech.io/c/respuesta-activa` una vez que el DNS apunte al VPS.

## Nota sobre nginx

`deploy/nginx/chra.elatech.io.conf` queda como alternativa si se publica en un
host con nginx en lugar de l-uploader. No usar ambos caminos para los mismos
dominios.
