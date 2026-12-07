package com.innmex.uriel

import android.os.Bundle
import android.content.Context
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.io.File
import java.text.SimpleDateFormat
import java.util.*

data class Msg(val quien: String, val texto: String)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { UrielApp(this) }
    }
}

@Composable
fun UrielApp(ctx: Context) {
    var entrada by remember { mutableStateOf("") }
    var mensajes by remember {
        mutableStateOf(
            listOf(
                Msg(
                    "URIEL",
                    "[ESTADO] Listo\n[ACCIÓN] Esperando orden de Saul\n[RESULTADO] Sistema v7.2 cargado\n[NOTA] Usa: listar, crear archivo, rea setup"
                )
            )
        )
    }
    var cargando by remember { mutableStateOf(false) }

    Column(Modifier.fillMaxSize().background(Color.Black).padding(12.dp)) {
        Text("U.R.I.E.L. v7.2", color = Color(0xFFFFD700), fontSize = 28.sp, fontWeight = FontWeight.Black)
        Text("Agente Local • REA Ready", color = Color.Gray, fontSize = 12.sp)
        Text("Admin: Saul", color = Color(0xFF00E5FF), fontSize = 12.sp)
        Spacer(Modifier.height(12.dp))

        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(mensajes) { m ->
                Card(
                    colors = CardDefaults.cardColors(
                        containerColor = if (m.quien == "SAUL") Color(0xFF1E3A5F) else Color(0xFF1A1A1A)
                    ),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Column(Modifier.padding(12.dp)) {
                        Text(
                            m.quien,
                            color = if (m.quien == "SAUL") Color(0xFF00E5FF) else Color(0xFFFFD700),
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold
                        )
                        Text(m.texto, color = Color.White, fontSize = 14.sp)
                    }
                }
            }
        }

        if (cargando) LinearProgressIndicator(Modifier.fillMaxWidth(), color = Color(0xFFFFD700))
        Spacer(Modifier.height(8.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { entrada = "listar archivos" }) { Text("Listar", fontSize = 11.sp) }
            Button(onClick = { entrada = "rea setup" }) { Text("REA Setup", fontSize = 11.sp) }
            Button(onClick = { entrada = "crear archivo hola.txt" }) { Text("Crear", fontSize = 11.sp) }
        }

        Spacer(Modifier.height(8.dp))

        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = entrada,
                onValueChange = { entrada = it },
                modifier = Modifier.weight(1f),
                placeholder = { Text("Saul: escribe orden...", color = Color.Gray) }
            )
            Button(
                onClick = {
                    if (entrada.isBlank()) return@Button
                    val orden = entrada
                    mensajes = mensajes + Msg("SAUL", orden)
                    entrada = ""
                    cargando = true
                    val respuesta = procesarUriel(ctx, orden)
                    mensajes = mensajes + Msg("URIEL", respuesta)
                    cargando = false
                },
                colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFFFD700))
            ) { Text("▶", color = Color.Black, fontWeight = FontWeight.Black) }
        }
    }
}

fun procesarUriel(ctx: Context, orden: String): String {
    val dir = File(ctx.getExternalFilesDir(null), "uriel_workspace").apply { mkdirs() }
    val lower = orden.lowercase()
    val fecha = SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.getDefault()).format(Date())

    return when {
        lower.contains("listar") -> {
            val lista = dir.listFiles()
                ?.joinToString("\n") { it.name + if (it.isDirectory) "/" else "" }
                ?: "(vacío)"
            "[ESTADO] Listado OK\n[ACCIÓN] listar_directorio\n[RESULTADO]\n$lista\n[NOTA] Workspace en tu celular"
        }
        lower.contains("rea") || lower.contains("setup") ->
            "[ESTADO] REA listo\n[ACCIÓN] referencia\n[RESULTADO] Comando para tu PC:\nnpx rea-agents setup\nRepo: github.com/morluto/rea\n[NOTA] Solo software con permiso"
        lower.contains("crear") || lower.contains("escribir") -> {
            File(dir, "hola.txt").writeText("Hola Saul soy URIEL v7.2\nFecha: $fecha\nCreado desde APK")
            "[ESTADO] Escrito\n[ACCIÓN] escribir_archivo hola.txt\n[RESULTADO] Creado en uriel_workspace/hola.txt\n[NOTA] Autorizado por Saul"
        }
        lower.contains("posada") ->
            "[ESTADO] Posada\n[ACCIÓN] Recordar evento\n[RESULTADO] Viernes 11 Dic, 7PM\nCasa de Rey, Col Aurora, Priv Coronel Manuel Oyervides\n[NOTA] ¿Cuento contigo? Sí o No"
        else ->
            "[ESTADO] Orden recibida\n[ACCIÓN] Analizando: $orden\n[RESULTADO] Prueba: listar archivos, crear archivo, rea setup\n[NOTA] Metodología REA"
    }
}
