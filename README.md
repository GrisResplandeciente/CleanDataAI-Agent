# CleanDataAI Agent

Plataforma web Full Stack diseñada para automatizar el flujo ETL (Extracción, Transformación y Carga), el perfilado estadístico y el análisis visual de conjuntos de datos comerciales y de e-commerce.

Esta solución optimiza la limpieza y validación de planillas mediante una arquitectura por capas, aplicando algoritmos de Machine Learning para detección de anomalías y modelos de lenguaje para generar reportes ejecutivos de forma automática.

---

## Vista Previa

### 1. Carga de archivos y flujo automatizado
![Pantalla principal de CleanDataAI](./docs/images/1.png)

### 2. Perfilado estadístico e inferencia semántica
![Reporte de perfilado automático](./docs/images/4.0.png)

### 3. Dashboard interactivo automático (Plotly.js)
![Dashboard interactivo - Resumen Ejecutivo](./docs/images/Captura%20de%20pantalla%202026-12-25%20142243.png)

### 4. Reporte Narrativo con IA (Groq)
![Reporte narrativo generado con IA](./docs/images/Captura%20de%20pantalla%202026-12-25%20142459.png)

<details>
<summary><strong>Ver más capturas (estado del proceso, tabla limpia con outliers y análisis detallado)</strong></summary>

#### Estado del proceso en 2 fases
![Estado del proceso completado](./docs/images/3.png)

#### Dataset limpio, normalización multidivisa y detección de outliers (`IsolationForest`)
![Tabla limpia y scores de outliers](./docs/images/4.1.png)

#### Dashboard interactivo — Análisis detallado (Mapa de calor, histograma y calendario)
![Dashboard interactivo - Análisis detallado](./docs/images/Captura%20de%20pantalla%202026-12-25%20142318.png)

</details>

<!-- Si subes el PDF final a docs/, descomenta la siguiente línea:
> 📄 **Ejemplo real exportado:** [Ver Reporte Narrativo en PDF](./docs/ejemplo_reporte_narrativo.pdf)
-->

---

## Stack Tecnológico

- **Backend:** Python 3.10+, FastAPI, Uvicorn, Pandas, NumPy, Scikit-learn
- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Visualización y Exportación:** Plotly.js, WeasyPrint / wkhtmltopdf
- **IA Generativa:** API de Groq (`openai/gpt-oss-120b`, configurable vía `GROQ_MODEL`)
- **Testing y Dependencias:** `pytest`, `pip`, `npm`

## Características Principales

- **Ingesta Multiformato y Procesamiento Asíncrono en 2 Fases:** Interfaz *drag-and-drop* (carga simple y múltiple) compatible con `.csv`, `.xlsx`, `.xls` y `.ods` (hasta **20 MB** por archivo), con trazabilidad por UUID, bitácora de ejecución en JSONL y limpieza de temporales.
- **Limpieza y Estandarización Inteligente:** Módulos automatizados para inferencia de tipos y roles semánticos, eliminación de duplicados y espacios sobrantes, normalización de fechas ISO (`YYYY-MM-DD`) y conversión multidivisa (`CLP`, `USD`, `EUR`) a moneda base (`CLP`).
- **ETL Multicanal (E-commerce):** Unificación de exportaciones de Shopify, Mercado Libre (cruce de ventas y envíos por `venta_id`) e Instagram Shop en un esquema canónico sin duplicar ingresos.
- **Detección de Anomalías (Machine Learning):** Implementación de `IsolationForest` (`scikit-learn`) sobre variables numéricas para etiquetar registros atípicos (`is_outlier`, `outlier_score`).
- **Inteligencia de Negocios y Exportación a PDF:** Generación automática de un **Dashboard interactivo en HTML (Plotly.js)** con KPIs y 10 gráficos, junto con artefactos descargables:
  - **Reporte de Perfilado** (HTML, CSV y PDF).
  - **Detalle de Limpieza** (HTML, PDF y paquete ZIP).
  - **Reporte Narrativo con IA:** Interpretación de cada gráfico alimentada con métricas y acumulados precalculados en Python (evitando alucinaciones numéricas) y manejo de fallos (*graceful fallback*) si la API externa no está disponible.
- **Autenticación y Flujo SaaS Demostrativo:** Acceso *passwordless* (Magic Link y código OTP con cookies `HttpOnly`), simulación de planes multimoneda y formulario de soporte.

## Alcance Actual (MVP) y Roadmap v2

- **Alcance actual:** Prototipo funcional desarrollado como proyecto de título en Ingeniería en Informática, optimizado y validado sobre planillas tabulares comerciales/transaccionales y de RRHH.
- **Roadmap v2:** Desacoplar la inferencia de esquemas mediante mapeo semántico asistido por LLM con salida JSON estricta, confirmación manual previa de columnas y entrenamiento de los clasificadores del módulo `app/application/ml/`.

## Estructura del Proyecto

- `/app`: API REST en FastAPI, arquitectura por capas (`api`, `application`, `domain`, `infrastructure`, `services`), pipeline ETL, limpieza, `IsolationForest` y generación de reportes.
- `/frontend`: Interfaz de usuario, manejo de estados y vistas de previsualización en React + TypeScript.
- `/docs`: Capturas de pantalla y documentación visual del flujo.
- `/tests`: Pruebas automatizadas y validación del flujo con `pytest`.
- *(Los directorios locales `runs/` y `data/` se crean automáticamente en tiempo de ejecución para almacenar artefactos temporales y estado de procesos).*

## Instalación y Configuración

### 1. Clonar el repositorio

```bash
git clone [https://github.com/GrisResplandeciente/CleanDataAI-Agent.git](https://github.com/GrisResplandeciente/CleanDataAI-Agent.git)
cd CleanDataAI-Agent
```

### 2. Backend

```bash
python -m venv .venv

# Activar entorno virtual en Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

# Activar entorno virtual en Linux/Mac:
# source .venv/bin/activate

pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

*(Opcional: copia `.env.example` como `.env` en la raíz y define `GROQ_API_KEY=tu_clave` para habilitar el análisis narrativo con Groq; sin clave, el sistema opera con fallback generando igual el perfilado, CSV limpio, dashboard y PDFs).*

### 3. Frontend (en una segunda terminal)

```bash
cd frontend
npm install
npm run dev
```

## Información de Contacto

**Daniel Abraham Sebastián Arias Arias**  
Ingeniero en Informática

- GitHub: [https://github.com/GrisResplandeciente](https://github.com/GrisResplandeciente)

