# Política de seguridad

## Principio central: el repositorio no contiene datos personales

Este proyecto es público y está pensado para que cada pareja use **su propia instancia**.
En el código nunca debe haber:

- mensajes, notas, fotos ni nombres reales,
- claves, tokens ni contraseñas,
- bases de datos (`*.db`) ni carpetas `uploads/` o `data/`.

Todo eso vive en el almacenamiento que cada usuario configura (SQLite local o su propio
proyecto de Supabase) y en variables de entorno (`backend/.env`, ignorado por git).

Protecciones automáticas: `.gitignore`, hook de **gitleaks** (pre-commit) y el mismo
escaneo en GitHub Actions. Los datos de ejemplo siempre son ficticios.

## Reportar una vulnerabilidad

Abre un *Security Advisory* privado en la pestaña **Security** del repositorio de GitHub.
No publiques detalles de la vulnerabilidad en un issue público.

## Si subiste un secreto por error

1. **Revócalo y genera uno nuevo** (borrar el commit no basta: asume que ya se filtró).
2. Limpia el historial si hace falta (`git filter-repo`).
3. Revisa los logs de acceso de tu proveedor.

## Alcance y límites honestos

Este proyecto se **alinea** con controles del Anexo A de ISO/IEC 27001:2022
(ver [docs/iso27001-mapping.md](docs/iso27001-mapping.md)), pero **no está certificado**:
la certificación aplica a organizaciones, no a repositorios de código.
