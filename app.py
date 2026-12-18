import os
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "clave-academica-temporal-cambiar-en-prod")


def evaluar_estudiante(nombre, medio, fin, asistencia, recuperacion=None):
    promedio = (medio + fin) / 2.0
    requiere_recuperacion = False
    estado = ""
    aprobado = False

    if asistencia < 70:
        estado = "REPROBADO POR FALTAS"
    elif promedio >= 7:
        estado = "APROBADO"
        aprobado = True
    elif promedio >= 5:
        if recuperacion is None:
            requiere_recuperacion = True
            estado = "DEBE RENDIR RECUPERACION"
        else:
            if recuperacion >= 7:
                estado = "APROBADO CON RECUPERACION"
                aprobado = True
            else:
                estado = "REPROBADO POR RECUPERACION"
    else:
        estado = "REPROBADO POR NOTAS"

    return {
        "nombre": nombre,
        "medio": round(medio, 2),
        "fin": round(fin, 2),
        "asistencia": round(asistencia, 2),
        "promedio": round(promedio, 2),
        "recuperacion": round(recuperacion, 2) if recuperacion is not None else None,
        "requiere_recuperacion": requiere_recuperacion,
        "estado": estado,
        "aprobado": aprobado,
    }


def calcular_resumen(estudiantes):
    total = len(estudiantes)
    aprobados = sum(1 for e in estudiantes if not e["requiere_recuperacion"] and e["aprobado"])
    reprobados = sum(1 for e in estudiantes if not e["requiere_recuperacion"] and not e["aprobado"])
    pendientes = sum(1 for e in estudiantes if e["requiere_recuperacion"])
    return {
        "total": total,
        "aprobados": aprobados,
        "reprobados": reprobados,
        "pendientes": pendientes,
    }


@app.route("/", methods=["GET", "POST"])
def index():
    estudiantes = session.get("estudiantes", [])
    error = None
    pendiente_idx = None

    for idx, est in enumerate(estudiantes):
        if est.get("requiere_recuperacion"):
            pendiente_idx = idx
            break

    if request.method == "POST":
        accion = request.form.get("accion", "agregar")

        if accion == "limpiar":
            session.pop("estudiantes", None)
            return redirect(url_for("index"))

        if accion == "recuperacion" and pendiente_idx is not None:
            try:
                rec = float(request.form["recuperacion"])
                if not (0 <= rec <= 10):
                    raise ValueError
                est = estudiantes[pendiente_idx]
                actualizado = evaluar_estudiante(
                    est["nombre"],
                    est["medio"],
                    est["fin"],
                    est["asistencia"],
                    recuperacion=rec,
                )
                estudiantes[pendiente_idx] = actualizado
                session["estudiantes"] = estudiantes
                return redirect(url_for("index"))
            except (KeyError, ValueError):
                error = "Ingresa una nota de recuperación válida entre 0 y 10."

        if accion == "agregar":
            if pendiente_idx is not None:
                error = "Primero registra la nota de recuperación del estudiante pendiente."
            else:
                try:
                    nombre = request.form["nombre"].strip()
                    medio = float(request.form["medio"])
                    fin = float(request.form["fin"])
                    asistencia = float(request.form["asistencia"])

                    if not nombre:
                        error = "El nombre del estudiante es obligatorio."
                    elif not (0 <= medio <= 10 and 0 <= fin <= 10 and 0 <= asistencia <= 100):
                        error = "Revisa los rangos: notas de 0 a 10 y asistencia de 0 a 100."
                    else:
                        registro = evaluar_estudiante(nombre, medio, fin, asistencia)
                        estudiantes.append(registro)
                        session["estudiantes"] = estudiantes
                        return redirect(url_for("index"))
                except (KeyError, ValueError):
                    error = "Verifica que todos los campos numéricos sean válidos."

    resumen = calcular_resumen(estudiantes)
    pendiente = estudiantes[pendiente_idx] if pendiente_idx is not None else None

    return render_template(
        "index.html",
        estudiantes=estudiantes,
        resumen=resumen,
        pendiente=pendiente,
        error=error,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
