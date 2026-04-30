# CleanDataAI Agent

CleanDataAI Agent es una plataforma web integral diseñada para automatizar el flujo ETL (Extracción, Transformación y Carga) y el análisis avanzado de conjuntos de datos comerciales. Está enfocada especialmente en el procesamiento de transacciones de e-commerce y ventas a través de redes sociales (Instagram, Facebook, entre otras). 

Esta solución permite a ingenieros y equipos de datos optimizar el procesamiento de información mediante una arquitectura moderna, aplicando algoritmos de Machine Learning y garantizando la integridad de los datos para generar insights de negocio de forma automática.

## Stack Tecnológico

- Backend: Python (FastAPI, Pandas, NumPy, Scikit-learn)
- Frontend: React con TypeScript
- Gestión de dependencias: pip, npm
- Entorno de desarrollo: Linux / Windows

## Características Principales

- Ingesta Multiformato: Interfaz drag-and-drop intuitiva que soporta la carga de archivos CSV, Excel (XLSX, XLS) y JSON (hasta 50MB).
- Limpieza y Estandarización Inteligente: Módulos automatizados para el tratamiento de valores nulos, eliminación de duplicados, normalización de formatos de fecha y extracción/unificación de divisas a una moneda base (ej. CLP).
- Detección de Anomalías (Machine Learning): Implementación de Isolation Forest para la identificación algorítmica de outliers y comportamientos atípicos en las transacciones.
- Inteligencia de negocios Automatizado: Procesamiento de datos limpios para la generación de un Dashboard interactivo en HTML y la exportación de documentos PDF listos para la toma de decisiones:
  - Reporte Narrativo.
  - Reporte de Perfilado.
  - Detalle de Limpieza.
- Arquitectura Modular: Código estructurado en el backend (API REST) y frontend para facilitar la escalabilidad y la futura integración de nuevos modelos predictivos.

## Estructura del Proyecto

- /app: Núcleo de la lógica de negocio, servicios, algoritmos de limpieza y endpoints de la API (Python/FastAPI).
- /frontend: Interfaz de usuario, manejo de estados de carga y componentes de visualización (React/TypeScript).
- /data: Directorio destinado al almacenamiento temporal de datasets de prueba y resultados procesados.
- /tests: Implementación de pruebas unitarias y validación del flujo de procesamiento.

## Instalación y Configuración

### Backend

1. Clonar el repositorio.
2. Crear un entorno virtual: python -m venv .venv
3. Activar el entorno virtual:
   - Windows: .\.venv\Scripts\Activate.ps1
   - Linux/Mac: source .venv/bin/activate
4. Instalar dependencias: pip install -r requirements.txt
5. Ejecutar el servidor: uvicorn app.main:app --reload

### Frontend

1. Acceder al directorio: cd frontend
2. Instalar dependencias: npm install
3. Iniciar la aplicación: npm run dev

## Información de Contacto

Daniel Abraham Sebastián Arias Arias
Ingeniero en Informática | Técnico Analista Programador

- GitHub: https://github.com/GrisResplandeciente
- Correo electrónico: arias.arias.daniel@outlook.com