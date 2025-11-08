
🍞 Bakery Backend — Predictive Delivery ETA
===========================================

Este proyecto implementa un **sistema de predicción de tiempos de entrega (ETA)** para una aplicación de pedidos. Usa **Python + FastAPI/Flask**, **MongoDB**, **Redis** y un modelo de **Machine Learning (XGBoost)** entrenado mediante un pipeline modular.

🚀 Estructura principal
-----------------------

    app/
    ├─ api/              # Endpoints HTTP
    ├─ common/           # Configuración compartida, helpers
    ├─ core/             # Inicialización del servidor
    ├─ domain/           # Entidades de negocio
    ├─ infra/            # Conexiones externas (Mongo, Redis, etc.)
    │  └─ mongo/         # Modelos y repositorios
    ├─ jobs/             # Tareas agendadas (reentrenamiento, workers)
    ├─ ml/               # Modelos y pipelines de Machine Learning
    │  ├─ data/          # Dataset base y artefactos
    │  ├─ models/        # Modelos entrenados (.joblib)
    │  ├─ pipeline/      # Entrenamiento y evaluación
    │  └─ jobs/          # Reentrenamiento automático
    ├─ services/         # Lógica de negocio reutilizable
    ├─ sockets/          # Comunicación en tiempo real (si aplica)
    ├─ utils/            # Utilidades genéricas
    └─ main.py           # Punto de entrada del API
    

🧩 Requisitos
-------------

*   **Python 3.11+**
*   **pip / venv**
*   **Docker & Docker Compose** (para levantar el stack completo)
*   (opcional) Redis CLI para monitorear colas
*   (opcional) Mongo Compass para visualizar los datos

🧠 Entorno virtual (local)
--------------------------

    # Crear entorno
    python -m venv env
    
    # Activar
    # Windows:
    env\Scripts\activate
    # Linux/Mac:
    source env/bin/activate
    
    # Instalar dependencias
    pip install -r requirements.txt
    

🏁 Ejecución del API (solo backend)
-----------------------------------

Si ya tienes Mongo y Redis corriendo localmente (por ejemplo con Docker Desktop o Atlas):

    python app/main.py

Esto iniciará únicamente el **API** (sin workers ni jobs). Útil para desarrollo rápido, depuración o endpoints administrativos.

🐳 Ejecución completa con Docker Compose
----------------------------------------

Para levantar **toda la infraestructura** (API + MongoDB + Redis + RQ Worker + Scheduler):

    docker-compose -f docker-compose.dev.yml up --build

Servicios incluidos:

*   api: backend principal.
*   mongo: base de datos NoSQL (persistencia de predicciones, métricas, modelos).
*   redis: backend de colas.
*   rq-worker: procesa jobs (reentrenamiento, batchs).
*   rq-scheduler: agenda el reentrenamiento automático del modelo ETA.
*   (opcional) mongo-express: UI web para inspeccionar la base.

Para detener y limpiar contenedores:

    docker-compose -f docker-compose.dev.yml down

⚙️ Variables de entorno (.env)
------------------------------

Ejemplo base:

    # Mongo
    MONGO_URL=mongodb://mongo:27017
    MONGO_DB=bakery
    
    # Redis
    REDIS_URL=redis://redis:6379/0
    
    # ML Model
    MODEL_PATH=app/ml/models/eta_xgb_pipeline.joblib
    MODEL_NAME=xgb_eta
    
    # Retraining
    RETRAIN_ENABLED=true
    RETRAIN_SCHEDULE_MODE=cron
    RETRAIN_CRON=0 2 * * *          # diario a las 2AM
    RETRAIN_SINCE_DAYS=30
    RETRAIN_MIN_IMPROVEMENT_PCT=0.03
    RETRAIN_AUTO_ACTIVATE=true
    

🧠 Reentrenamiento automático
-----------------------------

El job de reentrenamiento (`app/ml/jobs/retrain_eta.py`) ejecuta:

1.  Recolecta datos recientes desde `eta_predictions` (Mongo).
2.  Entrena un nuevo modelo XGBoost.
3.  Evalúa (MAE, RMSE, R², MAPE).
4.  Compara con el modelo activo.
5.  Si mejora, **lo activa automáticamente** y lo registra en `model_registry`.

Puedes lanzarlo manualmente:

    python app/ml/jobs/retrain_eta.py

O dejarlo en cola cada cierto tiempo con `rq-scheduler` (según configuración en `.env`).

🧪 Evaluación del modelo
------------------------

    [OK] MAE:  4.233 min
    [OK] RMSE: 5.373 min
    [OK] R2:   0.642
    [OK] MAPE: 18.78%
    [OK] ≤3 min: 43.3%
    [OK] ≤5 min: 65.9%
    [OK] ≤10 min: 94.2%
    

Estas métricas se guardan automáticamente en `app/ml/models/meta.json` y en la colección `model_registry` de Mongo.

✅ Buenas prácticas
------------------

*   Usa `docker-compose.dev.yml` en desarrollo y define un `docker-compose.prod.yml` limpio para despliegues.
*   Versiona tus modelos entrenados (`eta_xgb_pipeline_YYYYMMDD_HHMMSS.joblib`).
*   No expongas Redis/Mongo en producción sin autenticación.
*   Ejecuta los jobs solo desde el contenedor scheduler.