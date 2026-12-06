#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="${CONTAINER_NAME:-flask-cicd-app}"
APP_PORT="${APP_PORT:-5000}"
APP_HOST="${APP_HOST:-}"

echo "[INFO] Vérification de l'état du conteneur '${CONTAINER_NAME}'..."
RUNNING="$(docker inspect -f '{{.State.Running}}' "${CONTAINER_NAME}" 2>/dev/null || echo "false")"
if [ "${RUNNING}" != "true" ]; then
  echo "[ERREUR] Le conteneur '${CONTAINER_NAME}' n'est pas en cours d'exécution."
  docker logs --tail 50 "${CONTAINER_NAME}" 2>/dev/null || true
  exit 1
fi
echo "[OK] Le conteneur '${CONTAINER_NAME}' est actif."

resolve_base_url() {
  if [ -n "${APP_HOST}" ]; then
    echo "http://${APP_HOST}:${APP_PORT}"
    return
  fi

  if curl -fsS --max-time 2 "http://127.0.0.1:${APP_PORT}/health" >/dev/null 2>&1; then
    echo "http://127.0.0.1:${APP_PORT}"
    return
  fi

  if [ -f /.dockerenv ]; then
    CONTAINER_IP="$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "${CONTAINER_NAME}" 2>/dev/null || true)"
    if [ -n "${CONTAINER_IP}" ] && curl -fsS --max-time 2 "http://${CONTAINER_IP}:5000/health" >/dev/null 2>&1; then
      echo "http://${CONTAINER_IP}:5000"
      return
    fi

    if curl -fsS --max-time 2 "http://host.docker.internal:${APP_PORT}/health" >/dev/null 2>&1; then
      echo "http://host.docker.internal:${APP_PORT}"
      return
    fi
  fi

  echo "http://127.0.0.1:${APP_PORT}"
}

echo "[INFO] Attente de disponibilité du endpoint /health..."
BASE_URL=""
HEALTH_BODY=""
for attempt in $(seq 1 15); do
  BASE_URL="$(resolve_base_url)"
  if HEALTH_BODY="$(curl -fsS --max-time 3 "${BASE_URL}/health" 2>/dev/null)"; then
    if echo "${HEALTH_BODY}" | grep -Eq '"status"[[:space:]]*:[[:space:]]*"ok"'; then
      echo "[OK] /health répond sur ${BASE_URL}/health : ${HEALTH_BODY}"
      break
    fi
  fi
  if [ "${attempt}" -eq 15 ]; then
    echo "[ERREUR] L'application n'a pas répondu correctement sur /health après 15 tentatives (${BASE_URL})."
    docker logs --tail 50 "${CONTAINER_NAME}" || true
    exit 1
  fi
  sleep 2
done

echo "[INFO] Vérification de la page d'accueil GET / ..."
HOME_CODE="$(curl -sS -o /dev/null -w '%{http_code}' "${BASE_URL}/")"
if [ "${HOME_CODE}" != "200" ]; then
  echo "[ERREUR] GET / a retourné HTTP ${HOME_CODE} (attendu: 200)."
  exit 1
fi
echo "[OK] GET / retourne HTTP 200."

echo "[INFO] Test fonctionnel de l'API /api/tasks (POST -> GET -> DELETE)..."
CREATE_RESP="$(curl -sS -w '\n%{http_code}' -X POST "${BASE_URL}/api/tasks" \
  -H 'Content-Type: application/json' \
  -d '{"title":"Smoke test CI/CD"}')"
CREATE_CODE="$(echo "${CREATE_RESP}" | tail -n1)"
CREATE_BODY="$(echo "${CREATE_RESP}" | sed '$d')"

if [ "${CREATE_CODE}" != "201" ]; then
  echo "[ERREUR] POST /api/tasks a retourné HTTP ${CREATE_CODE} : ${CREATE_BODY}"
  exit 1
fi

TASK_ID="$(python3 -c 'import json, sys; print(json.loads(sys.stdin.read())["id"])' <<< "${CREATE_BODY}")"
if [ -z "${TASK_ID}" ]; then
  echo "[ERREUR] Impossible d'extraire l'identifiant de la tâche créée."
  exit 1
fi

LIST_CODE="$(curl -sS -o /dev/null -w '%{http_code}' "${BASE_URL}/api/tasks")"
if [ "${LIST_CODE}" != "200" ]; then
  echo "[ERREUR] GET /api/tasks a retourné HTTP ${LIST_CODE}."
  exit 1
fi

DEL_CODE="$(curl -sS -o /dev/null -w '%{http_code}' -X DELETE "${BASE_URL}/api/tasks/${TASK_ID}")"
if [ "${DEL_CODE}" != "200" ]; then
  echo "[ERREUR] DELETE /api/tasks/${TASK_ID} a retourné HTTP ${DEL_CODE}."
  exit 1
fi

echo "[SUCCÈS] Toutes les vérifications du déploiement ont réussi sur ${BASE_URL}."
