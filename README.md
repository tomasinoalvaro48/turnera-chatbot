# Lógica del negocio

Tenemos 2 actores en nuestro dominio:
- *Dueño*: individuo o grupo encargado de la gestión de turnos del negocio.
- *Cliente*: individuo que requiere un turno.

La idea detras de este proyecto es quitarle la responsabilidad al Dueño de realizar tareas repetitivas del Flujo Básico del proceso de asignación de turnos mediante el uso de IA o un ChatBot personalizado, para que el Dueño solos e tenga que encargar de casos particulares o problemas con el Cliente.

# Arquitectura del Sistema

Este proyecto implementa un sistema de asignación de turnos automatizado a través de WhatsApp, con integración a Google Calendar y derivación a un agente humano mediante una aplicación móvil.

## Componentes Principales

La arquitectura se divide en cuatro bloques, con Chatwoot como el componente central del sistema.

**WhatsApp Cloud API (Meta):** Para simplificar el trabajo al Dueño, este panel de administración es gestionado por ingenieros designados. Administra el envío y recepción de mensajes, respetando las políticas de Meta (ventana de atención gratuita de 24 horas y plantillas de utilidad con costo para mensajes fuera de ventana).

**Chatwoot (Plataforma Omnicanal):** Núcleo e interfaz gráfica para el Dueño/negocio. Recibe los webhooks directamente desde Meta. Proporciona la aplicación móvil o web para que el Dueño reciba notificaciones push e intervenga manualmente cuando sea necesario.

**Servidor Backend *proyecto-turnos*:** Desarrollado a medida (Python) para manejar la lógica de negocio. Se conecta a Chatwoot bajo la figura de "Agent Bot". Recibe los mensajes entrantes desde Chatwoot, procesa la intención del usuario y determina si debe responder automáticamente o derivar al humano.

**Google Calendar API:** Base de datos de los turnos. El backend se autentica mediante una *Service Account* para consultar disponibilidad de horarios y registrar los nuevos turnos.

**Google Sheets API:** Se utiliza como base del conocimiento e interfaz para información referida al negocio y al Dueño.

## Flujo Básico

Pedir un turno exitosamente sigue este flujo:

1. El cliente envía un mensaje al número de WhatsApp de la peluquería.
2. WhatsApp Cloud API dispara un webhook hacia Chatwoot con el contenido del mensaje.
3. Chatwoot registra el mensaje en la base de datos y dispara un webhook secundario hacia el Servidor Backend.
4. * El Servidor Backend analiza el texto.
   * Consulta la API de Google Calendar para calcular los "huecos" libres.
   * Negocia el horario con el cliente.
   * Confirma y bloquea el espacio creando un evento en el calendario.
5. El Servidor Backend hace una petición HTTP a la API de Chatwoot con el texto de respuesta. Chatwoot se encarga de despacharlo hacia la API de WhatsApp, quien finalmente lo entrega al cliente.

## Flujo de Derivación (Human Handoff)

Si el cliente solicita hablar con una persona, o si el bot falla en la comprensión del mensaje:

1. El Servidor Backend detecta el error o la intención de "hablar con un humano".
2. El servidor detiene su procesamiento automático y envía una petición a la API de Chatwoot para cambiar el estado de la conversación (asignándola al agente humano).
3. Chatwoot envía una notificación push a la aplicación móvil del peluquero.
4. El peluquero abre la app, lee la conversación y responde directamente desde su teléfono.

*Nota: Mientras el peluquero responda dentro de la ventana de 24 horas desde el último mensaje del cliente, la comunicación es de texto libre y sin costo de plataforma.*