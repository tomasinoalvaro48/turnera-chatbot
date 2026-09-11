# Estrategia de Pruebas (Testing Strategy)

Este documento define las reglas estrictas sobre qué partes de la Arquitectura Hexagonal del proyecto serán sometidas a pruebas automatizadas utilizando el framework de pruebas seleccionado, y en qué etapa del desarrollo deben programarse.

## 1. Alcance de las Pruebas

Las pruebas se restringirán a las siguientes dos capas:

### A. Dominio y Casos de Uso (Core) -> Tests Unitarios
Para validar la lógica de negocio pura de forma aislada.
*   Los *use_cases* deben poder testearse utilizando mocks o fakes de los Ports, sin llamar a servicios externos o integraciones de terceros.
*   El Core no debe contener lógica del framework web ni de infraestructura externa. Si un test necesita mockear librerías de red o clientes HTTP, significa que se violó la arquitectura.

### B. API / Controladores -> Tests de Integración
Para validar la capa de entrada (ej. HTTP) gestionada por el framework web.
*   Se debe testear que los endpoints o controladores traducen correctamente las peticiones a llamadas de los `use_cases`. Esto incluye probar el correcto mapeo desde y hacia los DTOs de entrada y salida.
*   Estos tests no evalúan lógica de negocio, solo la serialización, deserialización y los códigos de respuesta.

Los Puertos (Ports) no se testean por ser interfaces abstractas, y los adaptadores de salida (Outbound) quedan excluidos.

## 2. Momento de Ejecución y Metodología

El desarrollo de los tests guía la programación.

### Fase 1: Tests Unitarios del Core (TDD y SBE)
*   Cuándo: Antes de escribir cualquier línea de código de producción.
*   Cómo: Se aplicará *Specification by Example (SBE)* y *Test-Driven Development (TDD)*.
*   Flujo:
    1. El desarrollador (o agente de IA) lee los escenarios *GIVEN-WHEN-THEN* detallados en el archivo correspondiente dentro del directorio `/features/`.
    2. Utilizando esos ejemplos como directiva, se programan los tests unitarios primero (Fase RED).
    3. Una vez que el test falla y se ha registrado el commit correspondiente, se desarrolla el código mínimo de producción para que pase (Fase GREEN).
    4. Se completa el ciclo aplicando TRIANGULATE y REFACTOR.

### Fase 2: Tests de Integración de la API
*   Cuándo: Después de que el Dominio y los Casos de Uso (Core) asociados a la feature estén completamente desarrollados, testeados en verde y aprobados.
*   Cómo: Se mockea el Caso de Uso previamente testeado, aislando el controlador. Se utilizan herramientas de simulación de red o clientes de prueba del framework web para lanzar peticiones simuladas y validar que los DTOs de entrada/salida se comuniquen de forma correcta con el Core ya estable.

## Estructura de directorios para las pruebas

```text
/proyecto
    ├── /src                 # Código fuente
    └── /tests               # Pruebas automatizadas
        │
        ├── configuracion_global # Fixtures globales de testing, mocks, clientes de prueba, etc.
        │
        ├── /unit            # Fase 1: Pruebas unitarias y SBE
        │   └── /core
        │       ├── /domain
        │       │     └── test_entidad       # Tests puros de la entidad principal
        │       └── /use_cases
        │             └── test_caso_de_uso   # Tests con mocks de los puertos
        │
        └── /integration     # Fase 2: Pruebas de integración HTTP
            └── /infrastructure
                └── /api
                      └── test_controlador   # Tests de los endpoints usando el cliente de pruebas
