# 🔒 Seguridad — Agente Jurídico IA Colombia

## Modelo de amenazas

### Activos a proteger

1. **Documentos legales cargados** — pueden incluir información sensible (tutelas con datos personales, contratos, etc.)
2. **Base vectorial** — contiene representaciones de los documentos
3. **Historial de consultas** — revela qué buscan los usuarios
4. **Infraestructura del modelo** — acceso al LLM podría ser abusado

### Amenazas identificadas

| Amenaza | Severidad | Estado |
|---------|-----------|--------|
| Inyección de prompt (jailbreak del LLM) | 🔴 Alta | Mitigación parcial |
| Fuga de datos de documentos sensibles | 🔴 Alta | Protegido (procesamiento local) |
| Denegación de servicio (consultas masivas) | 🟡 Media | Planificado (rate limiting) |
| Acceso no autorizado a la API | 🟡 Media | Planificado (JWT) |
| Respuestas incorrectas presentadas como verdad | 🟡 Media | Mitigación parcial (disclaimer + fuentes) |
| Escalación de privilegios en servidor | 🟡 Media | Planificado |

---

## Medidas implementadas (v4)

### Procesamiento local
- Todos los documentos se procesan y almacenan localmente.
- El modelo LLM corre en la máquina local (Ollama).
- No se envían datos a servicios externos.

### Prompt defensivo
- El system prompt instruye al modelo a responder SOLO con el contexto proporcionado.
- Se pide explícitamente que diga "no encontré esa información" cuando no hay contexto.
- Se limita el rol a "asistente jurídico" para reducir superficie de inyección.

### Citación de fuentes
- Cada respuesta incluye las fuentes consultadas (archivo, página, tipo de match).
- Permite al usuario verificar la información.

### Disclaimer
- El README y la interfaz incluyen disclaimer legal.

---

## Medidas planificadas (Fase 4+)

### Autenticación y autorización
```
- JWT con refresh tokens
- Roles: admin (subir docs, config), usuario (consultar)
- Sesiones con timeout
- Bloqueo después de N intentos fallidos
```

### Rate limiting
```
- Free tier: 10 consultas/minuto, 100/día
- Autenticado: 30 consultas/minuto, 500/día
- Admin: sin límite
- Implementación: Redis + middleware FastAPI
```

### Validación de entrada
```
- Longitud máxima de pregunta: 1000 caracteres
- Sanitización de caracteres especiales
- Detección de intentos de inyección de prompt
- Bloqueo de preguntas que intenten extraer el system prompt
```

### Protección de datos
```
- Base vectorial cifrada en reposo (AES-256)
- Logs anonimizados (sin contenido de preguntas en producción)
- Retención de logs limitada (30 días)
- Si se manejan datos personales: cumplimiento Ley 1581 de 2012
  (Protección de Datos Personales en Colombia)
```

### Protección contra inyección de prompt

Estrategias planificadas:
1. **Separación de contexto**: delimitar claramente el contexto legal del input del usuario.
2. **Validación de output**: verificar que la respuesta no contenga información del system prompt.
3. **Filtro de preguntas**: detectar patrones de inyección comunes.
4. **Monitoreo**: alertas cuando el modelo genera respuestas fuera de lo esperado.

### Infraestructura
```
- HTTPS obligatorio (Let's Encrypt)
- Firewall: solo puertos 443 (HTTPS) y 22 (SSH admin)
- Updates automáticos del SO
- Backups diarios de la base vectorial
- Monitoreo: Prometheus + alertas
```

---

## Consideraciones legales para Colombia

### Ley 1581 de 2012 — Protección de Datos Personales

Si el sistema maneja documentos con datos personales (ej: tutelas de usuarios):

- Requiere política de tratamiento de datos.
- Requiere autorización del titular para procesamiento.
- Los datos deben tener finalidad específica (consulta jurídica).
- El responsable debe garantizar seguridad de la información.
- El titular tiene derecho a conocer, actualizar, rectificar y suprimir sus datos.

### Ley 1273 de 2009 — Delitos informáticos

- Proteger contra acceso abusivo a sistema informático.
- Proteger la confidencialidad de datos almacenados.

### Disclaimer obligatorio

Todo frontend debe mostrar prominentemente:

> "Este sistema es una herramienta de consulta informativa y NO constituye asesoría jurídica profesional. Las respuestas son generadas por inteligencia artificial y pueden contener errores. Consulte siempre con un abogado titulado para decisiones legales."

---

## Reporte de vulnerabilidades

Si encuentras una vulnerabilidad de seguridad, por favor reporta de forma responsable:

1. **No** abras un issue público en GitHub.
2. Envía un correo a: [CORREO_SEGURIDAD]
3. Incluye: descripción, pasos para reproducir, impacto estimado.
4. Responderemos en máximo 48 horas.

---

*Última actualización: Febrero 2026*
