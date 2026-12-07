# Alineación con ISO/IEC 27001:2022 (Anexo A)

> ISO 27001 certifica el **sistema de gestión de seguridad de una organización**, no un
> repositorio. Este documento solo indica cómo el diseño del proyecto apoya controles
> del Anexo A. **No es una declaración de cumplimiento ni de certificación.**

Estado: ✅ implementado · 🟡 parcial · ⏳ planificado

| Control | Qué se hace | Estado |
|---|---|---|
| A.8.4 Acceso al código fuente | Repo público de solo lectura; cambios por PR. Activar protección de rama en GitHub | 🟡 |
| A.8.9 Gestión de configuración | Toda configuración y secretos por variables de entorno; `.env.example` sin valores reales | ✅ |
| A.5.15 / A.8.3 Control de acceso | Dos roles: admin (escribe) y espectador (solo lee), verificados en el servidor; sin claves configuradas la parte privada queda desactivada | ✅ |
| A.8.5 Autenticación segura | Contraseñas de mínimo 8 caracteres (la de la pareja guardada como hash scrypt), invitación de un solo uso que caduca en 7 días, comparación en tiempo constante, sesiones firmadas (HMAC) con caducidad de 30 días y bloqueo tras 5 intentos. Sin segundo factor | 🟡 |
| A.8.24 Uso de criptografía | HTTPS en el despliegue; cifrado en reposo del proveedor (Supabase). Bucket privado con URLs firmadas de 5 min | 🟡 |
| A.8.12 Prevención de fuga de datos | Imágenes re-codificadas sin EXIF (GPS, cámara, fecha); cartas bloqueadas no devuelven su contenido; avisos genéricos y cifrados, solo a servicios de push conocidos; `Cache-Control: no-store` | ✅ |
| A.8.28 Codificación segura | Consultas SQL parametrizadas; validación de imágenes por *magic bytes*, límite de 5 MB; nombres de archivo por UUID (sin path traversal); límites de longitud en la API | ✅ |
| A.8.8 Gestión de vulnerabilidades técnicas | Dependabot semanal | ✅ |
| A.5.34 Privacidad de datos personales | Sin analítica ni rastreadores; datos solo en la instancia de cada pareja | ✅ |
| A.8.10 Eliminación de información | Borrar una nota elimina también sus imágenes | ✅ |
| A.8.15 Registro de eventos | Logs de acceso sin contenido personal | ⏳ |
| A.8.6 Gestión de capacidad / abuso | Límite de intentos en el login (por origen y global) y límite general de peticiones, ambos en memoria | ✅ |
| A.8.25 / A.8.29 Ciclo de desarrollo seguro y pruebas | Tests en CI y escaneo de secretos (gitleaks) en cada PR | ✅ |

Pendientes conocidos: logs de acceso, exportación/borrado completo de datos por comando y
copias de seguridad (el plan gratuito de Supabase no las incluye).
