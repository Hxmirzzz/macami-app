# Alineación con ISO/IEC 27001:2022 (Anexo A)

> ISO 27001 certifica el **sistema de gestión de seguridad de una organización**, no un
> repositorio. Este documento solo indica cómo el diseño del proyecto apoya controles
> del Anexo A. **No es una declaración de cumplimiento ni de certificación.**

Estado: ✅ implementado · 🟡 parcial · ⏳ planificado

| Control | Qué se hace | Estado |
|---|---|---|
| A.8.4 Acceso al código fuente | Repo público de solo lectura; cambios por PR. Activar protección de rama en GitHub | 🟡 |
| A.8.9 Gestión de configuración | Toda configuración y secretos por variables de entorno; `.env.example` sin valores reales | ✅ |
| A.5.15 / A.8.3 Control de acceso | `/api/notes` y `/api/media` exigen token Bearer (comparación en tiempo constante); sin token configurado quedan desactivados | ✅ |
| A.8.5 Autenticación segura | Token compartido en esta etapa. Login por enlace mágico con lista de correos permitidos (2 personas) | ⏳ Fase 2 |
| A.8.24 Uso de criptografía | HTTPS en el despliegue; cifrado en reposo del proveedor (Supabase). Bucket privado con URLs firmadas de 5 min | 🟡 |
| A.8.12 Prevención de fuga de datos | Imágenes re-codificadas sin EXIF (GPS, cámara, fecha); cartas bloqueadas no devuelven su contenido; `Cache-Control: no-store` | ✅ |
| A.8.28 Codificación segura | Consultas SQL parametrizadas; validación de imágenes por *magic bytes*, límite de 5 MB; nombres de archivo por UUID (sin path traversal); límites de longitud en la API | ✅ |
| A.8.8 Gestión de vulnerabilidades técnicas | Dependabot semanal | ✅ |
| A.5.34 Privacidad de datos personales | Sin analítica ni rastreadores; datos solo en la instancia de cada pareja | ✅ |
| A.8.10 Eliminación de información | Borrar una nota elimina también sus imágenes | ✅ |
| A.8.15 Registro de eventos | Logs de acceso sin contenido personal | ⏳ |
| A.8.6 Gestión de capacidad / abuso | Límite de peticiones (rate limiting) en la API | ⏳ |
| A.8.25 / A.8.29 Ciclo de desarrollo seguro y pruebas | Tests en CI y escaneo de secretos (gitleaks) en cada PR | ✅ |

Pendientes conocidos antes de exponer la API en internet: login real (Fase 2), *rate
limiting*, logs de acceso y exportación/borrado completo de datos por comando.
