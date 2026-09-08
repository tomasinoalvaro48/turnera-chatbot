# Arquitectura del Sistema - Chatbot para Peluquería

Este proyecto implementa un sistema de asignación de turnos automatizado a través de WhatsApp, con integración a Google Calendar y derivación transparente a un agente humano mediante una aplicación móvil.

## Componentes Principales

La arquitectura se divide en cuatro bloques fundamentales, posicionando a Chatwoot como el enrutador central del sistema para evitar conflictos de webhooks y facilitar la escalabilidad.

1. **WhatsApp Cloud API (Meta):**
   * Actúa como la capa de presentación para el cliente final.
   * Administra el envío y recepción de mensajes, respetando las políticas de Meta (ventana de atención gratuita de 24 horas y plantillas de utilidad con costo para mensajes fuera de ventana).
2. **Chatwoot (Plataforma Omnicanal):**
   * Funciona como el núcleo de comunicaciones e interfaz gráfica para el negocio.
   * Recibe los webhooks directamente desde Meta.
   * Proporciona la aplicación móvil (iOS/Android) para que el peluquero reciba notificaciones push e intervenga manualmente cuando sea necesario.
3. **Servidor Backend (Agent Bot):**
   * Desarrollado a medida (Python, C# .NET o PHP) para manejar la lógica de negocio.
   * Se conecta a Chatwoot bajo la figura de "Agent Bot". Recibe los mensajes entrantes desde Chatwoot, procesa la intención del usuario y determina si debe responder automáticamente o derivar al humano.
4. **Google Calendar API:**
   * Funciona como la base de datos y motor de reservas.
   * El backend se autentica mediante una *Service Account* para consultar disponibilidad de horarios en tiempo real y registrar los nuevos eventos (turnos).

## Flujo de Datos (Ciclo de Vida del Mensaje)

El procesamiento de un turno exitoso sigue este flujo de eventos:

1. **Recepción:** El cliente envía un mensaje al número de WhatsApp de la peluquería.
2. **Entrada al Inbox:** WhatsApp Cloud API dispara un webhook hacia Chatwoot con el contenido del mensaje.
3. **Delegación al Bot:** Chatwoot registra el mensaje en la base de datos y dispara un webhook secundario hacia el Servidor Backend (Agent Bot).
4. **Procesamiento y Reserva:** 
   * El Servidor Backend analiza el texto.
   * Consulta la API de Google Calendar para calcular los "huecos" libres.
   * Negocia el horario con el cliente.
   * Confirma y bloquea el espacio creando un evento en el calendario.
5. **Respuesta Automática:** El Servidor Backend hace una petición HTTP a la API de Chatwoot con el texto de respuesta. Chatwoot se encarga de despacharlo hacia la API de WhatsApp, quien finalmente lo entrega al cliente.

## Flujo de Derivación (Human Handoff)

Si el cliente solicita hablar con una persona, o si el bot falla en la comprensión del mensaje:

1. El Servidor Backend detecta la anomalía o la intención de "hablar con un humano".
2. El servidor detiene su procesamiento automático y envía una petición a la API de Chatwoot para cambiar el estado de la conversación (asignándola al agente humano).
3. Chatwoot envía una notificación push a la aplicación móvil del peluquero.
4. El peluquero abre la app, lee el historial de la conversación (proporcionando contexto completo) y responde directamente tecleando desde su teléfono.
5. Mientras el peluquero responda dentro de la ventana de 24 horas desde el último mensaje del cliente, la comunicación es de texto libre y sin costo de plataforma.