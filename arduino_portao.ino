// Exemplo simples para Arduino.
// Recebe comando "ABRIR" pela serial e ativa um pino por alguns segundos.

const int PINO_RELE = 8;          // Ajuste para seu módulo relé
const unsigned long TEMPO_MS = 3000;

void setup() {
  pinMode(PINO_RELE, OUTPUT);
  digitalWrite(PINO_RELE, LOW);
  Serial.begin(9600);
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "ABRIR") {
      digitalWrite(PINO_RELE, HIGH);
      delay(TEMPO_MS);
      digitalWrite(PINO_RELE, LOW);
      Serial.println("OK");
    }
  }
}
