PROYECTO ANDROID U.R.I.E.L. v7.2 — COMPLETO Y COMPILABLE
=========================================================
El paquete original carecía de todo el proyecto Gradle (causa del fallo
garantizado en Actions: `./gradlew` no existía). Este entregable añade
los archivos faltantes + MainActivity.kt corregido (imports .* en lugar
de ._) + workflow corregido que usa Gradle directamente (no requiere el
wrapper binario, que no puede generarse como texto).

Copia cada bloque en el archivo indicado, respetando las rutas exactas.

=====================================================================
ARCHIVO: settings.gradle  (raíz del repo)
=====================================================================
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "URIEL"
include ':app'

=====================================================================
ARCHIVO: build.gradle  (raíz del repo)
=====================================================================
plugins {
    id 'com.android.application' version '8.5.2' apply false
    id 'org.jetbrains.kotlin.android' version '1.9.24' apply false
}

=====================================================================
ARCHIVO: gradle.properties  (raíz del repo)
=====================================================================
org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
org.gradle.daemon=false
android.useAndroidX=true
android.nonTransitiveRClass=true
kotlin.code.style=official

=====================================================================
ARCHIVO: app/build.gradle
=====================================================================
plugins {
    id 'com.android.application'
    id 'org.jetbrains.kotlin.android'
}

android {
    namespace 'com.innmex.uriel'
    compileSdk 34

    defaultConfig {
        applicationId "com.innmex.uriel"
        minSdk 24
        targetSdk 34
        versionCode 1
        versionName "7.2"
    }

    buildTypes {
        release {
            minifyEnabled false
        }
    }

    buildFeatures {
        compose true
    }
    composeOptions {
        kotlinCompilerExtensionVersion '1.5.14'
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = '17'
    }
}

dependencies {
    def composeBom = platform('androidx.compose:compose-bom:2024.05.00')
    implementation composeBom
    implementation 'androidx.activity:activity-compose:1.9.0'
    implementation 'androidx.compose.ui:ui'
    implementation 'androidx.compose.foundation:foundation'
    implementation 'androidx.compose.material3:material3'
}

=====================================================================
ARCHIVO: app/src/main/AndroidManifest.xml
=====================================================================
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <application
        android:label="U.R.I.E.L."
        android:icon="@android:drawable/ic_dialog_info"
        android:supportsRtl="true"
        android:theme="@android:style/Theme.Material.NoActionBar">

        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>

</manifest>

=====================================================================
ARCHIVO: app/src/main/java/com/innmex/uriel/MainActivity.kt
(CORREGIDO: wildcards .* en imports — el original tenía ._ y no compilaba)
=====================================================================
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
        lower.contains("crear") || lower.contains("escribir") -> {
            File(dir, "hola.txt").writeText("Hola Saul soy URIEL v7.2\nFecha: $fecha\nCreado desde APK")
            "[ESTADO] Escrito\n[ACCIÓN] escribir_archivo hola.txt\n[RESULTADO] Creado en uriel_workspace/hola.txt\n[NOTA] Autorizado por Saul"
        }
        lower.contains("rea") || lower.contains("setup") ->
            "[ESTADO] REA listo\n[ACCIÓN] referencia\n[RESULTADO] Comando para tu PC:\nnpx rea-agents setup\nRepo: github.com/morluto/rea\n[NOTA] Solo software con permiso"
        lower.contains("posada") ->
            "[ESTADO] Posada\n[ACCIÓN] Recordar evento\n[RESULTADO] Viernes 11 Dic, 7PM\nCasa de Rey, Col Aurora, Priv Coronel Manuel Oyervides\n[NOTA] ¿Cuento contigo? Sí o No"
        else ->
            "[ESTADO] Orden recibida\n[ACCIÓN] Analizando: $orden\n[RESULTADO] Prueba: listar archivos, crear archivo, rea setup\n[NOTA] Metodología REA"
    }
}

=====================================================================
ARCHIVO: .github/workflows/build-apk.yml  (CORREGIDO: usa Gradle
directamente vía setup-gradle — no necesita gradlew binario)
=====================================================================
name: Build URIEL APK

on:
  push:
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up JDK 17
        uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'

      - name: Set up Gradle
        uses: gradle/actions/setup-gradle@v4
        with:
          gradle-version: '8.7'

      - name: Build APK
        run: gradle assembleDebug --no-daemon

      - name: Upload APK
        uses: actions/upload-artifact@v4
        with:
          name: URIEL-v7.2-APK
          path: app/build/outputs/apk/debug/app-debug.apk
