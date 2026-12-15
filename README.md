# Calendario de Fnatic (LoL y Valorant)

Calendario al que te puedes suscribir con los próximos partidos de Fnatic en League of Legends y Valorant. Se actualiza solo cada 6 horas con una GitHub Action.

- **LoL:** Leaguepedia (lol.fandom.com)
- **Valorant:** vlrggapi (API comunitaria de vlr.gg). Solo trae los partidos del próximo mes más o menos: los más lejanos aparecen cuando se acerca la fecha.

Cada partido dura 2 h en el calendario (3 h en Valorant) y lleva un aviso 30 minutos antes.

## Suscribirse en el iPhone

1. Copia esta dirección:
   `https://raw.githubusercontent.com/LokuraPochu/fnatic-calendario/main/fnatic.ics`
2. **Ajustes → Apps → Calendario → Cuentas de calendario → Añadir cuenta → Otra → Añadir calendario suscrito**.
3. Pega la dirección, toca **Siguiente** y luego **Guardar**.
4. Opcional: en esa misma cuenta, pon **Obtener** cada hora para que el iPhone lo consulte más a menudo.

## Archivos

- `generar.py`: descarga los partidos y escribe `fnatic.ics` (solo usa la biblioteca estándar de Python).
- `cache.json`: últimos partidos de cada juego, por si una fuente falla.
- `.github/workflows/actualizar.yml`: lo ejecuta cada 6 horas y guarda los cambios.

Para actualizarlo a mano: pestaña **Actions → Actualizar calendario → Run workflow**.

Nota: GitHub pausa las tareas programadas en repositorios sin actividad durante 60 días. Si eso pasa, te llegará un correo de GitHub; basta con volver a activarla en la pestaña Actions.
