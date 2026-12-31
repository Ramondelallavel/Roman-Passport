# Servidor de Forja del Eclipse: Nakama con el módulo del juego dentro.
# Se construye desde la carpeta «forja-del-eclipse»:  docker build -f despliegue/Dockerfile .
ARG NAKAMA=3.43.1
FROM heroiclabs/nakama-pluginbuilder:${NAKAMA} AS obra
ARG GOPROXY=https://proxy.golang.org,direct
ENV GOPROXY=${GOPROXY} GOFLAGS=-buildvcs=false
WORKDIR /obra
COPY server/go.mod server/go.sum ./
RUN go mod download github.com/heroiclabs/nakama-common google.golang.org/protobuf
COPY server/internal ./internal
COPY server/cmd/plugin ./cmd/plugin
COPY server/cmd/marca ./cmd/marca
RUN go build -buildmode=plugin -trimpath -o /forja.so ./cmd/plugin && CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /marca ./cmd/marca

FROM heroiclabs/nakama:${NAKAMA}
COPY --from=obra /forja.so /nakama/modulos/forja.so
COPY --from=obra /marca /nakama/marca
COPY despliegue/forja.yml despliegue/arranque.sh /nakama/
HEALTHCHECK --interval=15s --timeout=8s --start-period=60s --retries=4 CMD ["/nakama/nakama", "healthcheck"]
ENTRYPOINT ["tini", "--", "bash", "/nakama/arranque.sh"]
