---
persona: oscar
ia: Claude Code (Claude Opus 5.5)
actualizado: 2026-11-30 18:00
zona_horaria: America/Bogota
---
# Manual de uso — Check Contactos

## Primer ingreso

1. Abra <http://localhost:5173>.
2. Escriba su **usuario** (su número de documento) y la **clave temporal** que le entregaron en persona.
3. El sistema le pide cambiar la clave antes de mostrar cualquier pantalla. La nueva clave:
   - tiene al menos 5 caracteres (puede incluir su nombre o su documento);
   - no puede ser la temporal ni una de sus 3 claves anteriores.
4. En el servidor de la empresa (red interna) equivocarse varias veces no bloquea la cuenta: puede volver a intentar de inmediato. En el servidor en Internet (VPS), 5 errores seguidos la bloquean durante 1 hora; un administrador puede desbloquearla reiniciando su clave.
5. Por seguridad, la sesión se cierra tras 30 minutos sin actividad. Un minuto antes aparece un aviso con el botón **Seguir conectado**.

## Pantallas

| Pantalla | Para qué sirve |
|---|---|
| **Tablero** | RTM y SOAT que vencen en los próximos 30 días, cumpleaños de hoy, llamadas del día y contactos nuevos del mes. Cada indicador lleva al listado filtrado. |
| **Contactos** | **Solo búsqueda:** al entrar no se lista nada. Escriba al menos 3 caracteres del nombre, del documento o de la **placa** (útil cuando el cliente no quiere dar sus datos); estado, mes de cumpleaños y **canal de contacto** afinan la búsqueda. La tabla no muestra la cédula: **clic en el nombre** abre la ficha (motos, RTM, SOAT y llamadas del cliente, con el documento). **Editar** y **Nuevo contacto** siguen en su lugar. Los contactos no se borran: se inhabilitan. |
| **Motos** | **Solo búsqueda** por placa (mínimo 3 caracteres). **Clic en la placa** abre el vehículo con su historial; el **propietario** aparece por nombre y lleva a su ficha. **Nueva moto** y **Editar** siguen en su lugar. La línea se elige después de la marca. |
| **Revisiones RTM** | **Solo búsqueda** por placa o número de certificado (mínimo 3 caracteres), o por rango de vencimiento (así llega el enlace del tablero). La tabla muestra placa (enlace al vehículo), vigencia, vencimiento, estado y propietario (enlace a su ficha); el número de certificado se ve al editar. **Registrar revisión** (si deja vacío el vencimiento, se calcula a un año), editar, marcar como duplicada o anular. Al editar se puede **corregir el número de certificado** mal digitado (si ya existe otro con ese número, la aplicación no lo deja); los abonos de esa RTM siguen vinculados a ella y la auditoría guarda el número anterior. Las RTM no se borran: se anulan. |
| **SOAT** | Igual que RTM: búsqueda por placa, número de póliza o rango de vencimiento. La tabla muestra placa, vigencia, vencimiento, estado y propietario, sin el número de póliza. **Registrar SOAT** con su aseguradora, editar, marcar como duplicada o anular. Al editar se pueden **corregir el número de póliza y la aseguradora**, con las mismas reglas que en RTM. Los SOAT no se borran: se anulan. |
| **Llamadas** | Pestañas Cumpleaños, RTM y SOAT (flechas ← → del teclado). **Pendientes de RTM y SOAT** se calculan desde los **vencimientos** del rango **Vence desde / Vence hasta** (por defecto, **hoy**; con **Limpiar fechas** también vuelve a hoy): aparecen las motos cuyo documento más reciente vence en ese rango y que aún no tienen una llamada realizada para esa fecha. Si la moto ya renovó, no aparece; solo se listan clientes habilitados que autorizan el canal. **Registrar llamada** en la fila deja lista la placa y la fecha; si ya hubo un intento sin éxito, la fila ofrece **Nuevo intento** y queda al final. La placa lleva al vehículo y el propietario a su ficha. En las tres pestañas (Cumpleaños, RTM y SOAT) **solo una llamada «Realizada» saca a la persona de pendientes**: si la llamada quedó como no realizada, ocupada o realizada sin éxito, sigue en la lista, al final, con su estado, sus intentos y su observación. **RTM y SOAT el mismo día:** si la RTM y el SOAT de una placa vencen el mismo día, la fila lo indica con la marca **RTM y SOAT el mismo día** en las dos pestañas: es una sola llamada al cliente. Al registrarla como «Realizada» en cualquiera de las dos (RTM o SOAT), queda también realizada en la otra, sale de ambas listas de pendientes y aparece en los dos historiales con la nota «Realizada junto con la llamada de …». Un intento sin éxito solo cuenta en la pestaña donde se registró. En **Cumpleaños**, pendientes muestra **Cumpleaños del periodo**. **Historial** es la bitácora de llamadas registradas, con rango **Llamada desde / Llamada hasta** y estado; por defecto muestra **las llamadas hechas hoy** y con **Limpiar fechas** muestra todas. En RTM y SOAT el rango es el día de la última llamada (columna **Última llamada**), no el del vencimiento; las llamadas del software antiguo no tienen ese día y solo se ven sin rango. |
| **Marcas y líneas** | Catálogos (administrador e ingeniero). Una marca o línea en uso no se puede eliminar. |
| **Usuarios** | Solo el administrador: crear cuentas, cambiar el rol, desactivar y reiniciar claves. La clave temporal se muestra **una sola vez**. |
| **Barra superior** | A la derecha: la luna o el sol cambia entre modo oscuro y claro; **su primer nombre** abre las opciones **Cambiar nombre** y **Actualizar contraseña**; la puerta cierra la sesión. En pantallas angostas, el botón de tres líneas muestra el menú. |

## Ficha del contacto: motos, RTM, SOAT y abonos

- **Agregar moto:** los datos del cliente (nombre, cédula y teléfono) aparecen solos y no se editan. Se escribe la placa (única), el tipo de vehículo (Motocicleta, Motocarro, Cuatrimoto, Ciclomotor, Mototriciclo o Automóvil), marca, línea, modelo, cilindraje y los vencimientos de SOAT y RTM. Un cliente puede tener varias motos.
- **Agregar RTM** y **Agregar SOAT:** si el cliente tiene varias motos, se elige en el desplegable **Moto**. Desde la página de una moto (**Motos → placa**) los mismos botones dejan la placa fija.
- **Observaciones:** en la tarjeta **Datos del contacto**, encima de las preferencias, hay un recuadro de hasta 500 caracteres para notas del cliente (por ejemplo, «Prefiere WhatsApp»). Pulse **Editar observaciones**, escriba (el contador muestra cuántos lleva) y **Guardar**. Pueden guardarlas el administrador y el usuario, y no exigen tener el SARLAFT completo.
- **Preferencias de contacto:** se cambian en la tarjeta **Datos del contacto** de la ficha (casillas de Cumpleaños, SOAT y RTM, y **Guardar preferencias**), no en **Editar contacto**. Al crear un contacto siguen apareciendo en el formulario, todas marcadas. Si el cumpleaños registrado no existe (por ejemplo, 31 de febrero), el canal de cumpleaños queda bloqueado hasta corregir la fecha en **Editar contacto**.
- **El cliente vendió la moto:** pulse **Desasociar** en la moto (tabla **Motos** de la ficha) o **Desasociar propietario** en la página de la moto, y confirme. La moto queda con **Propietario por definir**: sale de la ficha del vendedor, no se le hacen llamadas de RTM ni SOAT y no se le pueden crear abonos. Las revisiones que ya tenía siguen en la ficha del vendedor y su SARLAFT no cambia. Para asignar al nuevo dueño, use **Editar moto** y escriba su documento. Mientras no tenga propietario, para registrarle una RTM hay que marcar que la trae otra persona.
- **Editar desde la ficha y desde la moto:** en la ficha, cada moto tiene **Editar** y cada RTM y SOAT tiene **Editar**, **Corregir placa** y **Anular**. En la página de una moto, sus RTM y SOAT tienen los mismos botones. **Corregir placa** pasa la RTM o el SOAT a la moto de la placa correcta (si no existe se crea con los mismos datos) y avisa si la moto anterior quedó sin registros; la moto no se borra. Los registros anulados ya no se editan.
- **Registrar llamada (desde la moto):** en la página de una moto, el botón **Registrar llamada** abre un diálogo donde se elige el **Motivo** (RTM, SOAT o Ambos; solo los que su usuario puede registrar). La fecha objetivo viene precargada con el vencimiento de la RTM o del SOAT vigente de la moto (o con hoy si no hay). Con **Ambos** se guardan las dos llamadas; si una falla, el diálogo indica cuál quedó guardada y deja reintentar solo la que falló.
- **RTM aprobada o rechazada, y reingreso:** al registrar una RTM la pregunta **¿Fue aprobada?** viene en **Sí** (número de certificado, fecha, vencimiento —si se deja vacío, a un año— y RUNT). Con **No** se ocultan esos datos y se pide la **Fecha de la revisión**: la RTM queda **Rechazada**, sin vencimiento y sin llamadas de renovación; el SARLAFT se toma igual que en una aprobada (el cliente pagó la prueba). Las rechazadas también se editan (por ejemplo, para corregir la fecha), pero no se pueden aprobar editándolas: para eso está **Reingreso**. Las listas ponen primero las RTM aprobadas más recientes y las rechazadas después, y las listas muestran la columna **Resultado**. Mientras el reingreso esté disponible, la fila de la RTM rechazada tiene el botón **Reingreso**: se puede usar **una sola vez**, hasta 15 días calendario después de la revisión. Con **¿Aprobó en el reingreso? Sí** se pide el certificado, la fecha de aprobación (hoy por defecto), el vencimiento (a un año si se deja vacío) y el RUNT; la misma RTM pasa a aprobada y la persona **no** vuelve a contarse en el SARLAFT. Con **No** solo se anota la fecha y el caso se cierra. Si ya pasaron los 15 días, la aplicación lo avisa y hay que registrar una RTM nueva.
- **¿Quien trae la moto es otra persona?** Al registrar una RTM se ven los datos del propietario. Si la moto la trae otra persona (por ejemplo, un favor), marque la casilla **¿Quien trae la moto es una persona diferente al propietario?** y diligencie sus datos SARLAFT. Al escribir su documento, si ya está registrada sus datos se llenan solos; si no, queda registrada como contacto (sin llamadas de cumpleaños, SOAT ni RTM hasta que se activen).
- **Crear abono:** elija el tipo (Revisión técnico-mecánica o SOAT), la moto y el valor. Con **Agregar línea** el mismo recibo lleva varias líneas (**multiabono**), por ejemplo la RTM de una moto y el SOAT de otra del mismo cliente; el recibo muestra cada línea y el total. La fecha, el número de recibo y el valor en letras se llenan solos. Al guardar se abre el **recibo**, con los datos de CHECK LTDA. y la dirección y los teléfonos de la sede donde se creó: **Check Motos** (Carrera 4a No. 51-11/17 Sector Comercial; teléfonos 607 6111581 y 607 6224466; celular 320 802 2087) o **Motoestética** (Cra. 28 #46-54 Barrio Palmira; sin teléfonos fijos; celulares 323 242 5951 y 320 802 0798), con el botón **Imprimir** (solo se imprime el recibo).
- **Historial de abonos:** en la tarjeta **Abonos**, agrupado por placa (cada línea de un multiabono aparece en la moto de esa línea), con el **saldo disponible del cliente** y el de cada moto. Cada abono muestra su valor, lo **usado**, el **saldo** y **para qué se usó** (por ejemplo, «SOAT de ABC12D (póliza): $30.000»).
- **Hacer efectivo:** cuando el cliente paga una revisión o un seguro con sus abonos, pulse **Hacer efectivo** y elija **Usado para** (RTM o SOAT), la **moto que paga** y, si quiere, el **documento pagado**. Luego indique de dónde sale el dinero:
  - **Valor general:** un solo valor que se toma de todos los abonos del cliente, del recibo más antiguo al más nuevo, sin importar la moto ni el tipo.
  - **Valor por moto:** un valor para cada moto, que se toma solo de los abonos de esa moto. Se ve lo disponible de cada una y el total a usar.
  Un abono de RTM sirve para pagar un SOAT y al revés. Si se usa en parte, el abono queda **Activo** con el saldo que le queda; cuando el saldo llega a cero pasa a **Usado**.
- Los abonos no se borran: el administrador **anula** con un motivo un abono que aún no se ha usado, y el recibo queda con el sello ANULADO. El administrador también puede **editar** las líneas (tipo, moto y valor) de un abono que aún no se ha usado; el recibo conserva su número y su fecha, y la auditoría guarda los valores anteriores. Un abono usado, aunque sea en parte, ya no se anula ni se edita. **No se hace devolución de dinero.**
- **Imprimir saldo** (administrador y usuario): en la tarjeta **Abonos** de la ficha. Abre una hoja con los datos de CHECK LTDA., el cliente, el **saldo de hoy** (total y por moto) y todos sus recibos con sus líneas, lo que queda y para qué se usaron, con la fecha y quién la generó. Sirve para entregarla al cliente o compartirla dentro de la empresa. Cada consulta queda en la auditoría.
- **Informe de abonos** (menú **Informe de abonos**, solo administrador): elija el período (por defecto, el mes en curso) y pulse **Imprimir**. Muestra el resumen (recibidos, anulados y usados del período, por RTM y SOAT, y el saldo pendiente de hoy), el detalle de los abonos recibidos y de los usos con los recibos de donde salió el dinero. Cada consulta queda en la auditoría.

## SARLAFT

- El contacto se diligencia con el **mismo formato de la planilla SARLAFT** (tipo de documento, nombres y apellidos por separado, fecha y lugar de nacimiento, país, departamento, ciudad, actividad económica CIIU, moneda extranjera, hasta 3 cuentas bancarias y las 2 declaraciones). Los campos con asterisco son obligatorios al crear y al editar. Al editar un cliente del software antiguo que aún no tiene nombres y apellidos por separado, se llenan solos desde su nombre (las dos últimas palabras como apellidos; con dos palabras, la última): revíselos antes de guardar.
- Si un cliente tiene el SARLAFT incompleto, al abrir su ficha aparece el aviso **Actualización SARLAFT pendiente** con los datos que faltan y el botón **Actualizar ahora**. Mientras esté incompleto no se le puede registrar una RTM a su nombre (salvo que la moto la traiga otra persona, a quien se le toma el SARLAFT).
- **Exportar SARLAFT** (menú **SARLAFT**, administrador y usuario, para cuando el administrador no esté): elija un mes o un rango de fechas, pulse **Revisar** para ver cuántas personas tuvieron RTM y quiénes tienen el SARLAFT incompleto (con enlace a su ficha), y luego **Exportar SARLAFT**. El archivo es la planilla oficial (con sus listas desplegables) desde la fila 3; los incompletos no se incluyen.

## Calendario y fechas

- Las fechas se eligen en un calendario: clic en el campo o **Enter**. Flechas mueven el día, **Inicio/Fin** la semana, **RePág/AvPág** el mes; los selectores de mes y año saltan directo. **Escape** cierra. Solo se pueden elegir días que existen.
- En **Desde / Hasta** (y **Vence desde / hasta**, **Cumpleaños desde / hasta**), los dos calendarios dejan elegir cualquier día, mes y año (con las flechas o los desplegables de mes y año). Si el «Desde» queda después del «Hasta», el «Hasta» se corre a esa misma fecha, y al revés. **Limpiar fechas** quita el filtro.
- Fechas heredadas del sistema anterior que no se pudieron reparar (por ejemplo, año 3196) se muestran como **—**. Un cumpleaños imposible (como el 31 de febrero) se muestra como **— (Fecha inválida)**.

## Preferencias de contacto

En el formulario del contacto, **Preferencias de contacto** tiene una casilla por canal (Cumpleaños, SOAT, RTM) y **Seleccionar todos los canales**, que marca o desmarca los tres a la vez. Los contactos con cumpleaños imposible llegan con Cumpleaños desactivado: al abrirlos, el formulario lo avisa; corrija la fecha y vuelva a marcar Cumpleaños.

**Fecha de cumpleaños:** se elige en un calendario de enero a diciembre con los días de la semana del año en curso. Solo se guardan el día y el mes, por eso no hay selector de año. Las flechas del calendario (o RePág/AvPág) cambian de mes; **Limpiar** deja el contacto sin cumpleaños. El 29 de febrero siempre aparece, aunque el año en curso no sea bisiesto.

**Llamadas de cumpleaños:** la tarjeta **Cumpleaños del periodo** lista a quienes cumplen años entre **Cumpleaños desde** y **Cumpleaños hasta** (por defecto, hoy) y aún no tienen una llamada de cumpleaños realizada (cuenta la que se hizo hasta 30 días antes del periodo, así que la del año pasado no). Los intentos sin éxito siguen en la lista, al final, con **Nuevo intento**. Funciona aunque el periodo cruce el fin de año. El desplegable **Clientes fieles** deja solo a quienes compraron una revisión RTM o un SOAT en la empresa, para cualquiera de sus motos, en el **último año** o en los **últimos 2 a 5 años** (no cuentan los documentos anulados ni duplicados); con **Todos los clientes** no se filtra. El nombre de cada cliente es un enlace a su ficha. La bitácora de cumpleaños también muestra el nombre con enlace, en lugar de la cédula.

## Estados

- **RTM y SOAT:**
  - **Vigente** y **Vencido** se calculan solos con la fecha de vencimiento.
  - **Duplicado** y **Anulado** los marca un usuario.
  - **No (legado)** son 9 registros antiguos cuyo significado está por confirmar.
- **Llamadas:** Realizada, No realizada, Realizada sin éxito, Ocupada y Sin estado (este último solo aparece en datos antiguos).

## Errores

Si algo falla, el aviso rojo muestra un **código de soporte**. Cópielo y envíelo al administrador: con él se ubica el error exacto en los registros.

## Lo que el sistema no hace

No exporta, descarga ni imprime listados. Es una decisión deliberada para proteger los datos de los clientes. Las únicas excepciones son el recibo de abono, el saldo de abonos de un cliente (administrador y usuario), la planilla SARLAFT (administrador y usuario) y el informe de abonos (solo administrador), y las cuatro quedan registradas.
