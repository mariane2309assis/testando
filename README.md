# Portaria Virtual (Python + OpenCV + Arduino)

Projeto simples para iniciante:
- Cadastra rostos pela webcam.
- Treina um reconhecedor facial (LBPH).
- Reconhece em tempo real.
- Se o rosto for conhecido, envia `ABRIR` para o Arduino via serial.

## 1) Pré-requisitos

- Python 3.10+ (recomendado)
- Webcam funcionando
- Arduino (opcional para teste real)
- PyCharm

## 2) Instalação no PyCharm

1. Abra a pasta do projeto no PyCharm.
2. Crie/ative um ambiente virtual (`venv`).
3. Instale as dependências:

```bash
pip install -r requirements.txt
```

## 3) Configuração importante

No arquivo `main.py`, ajuste a porta serial:

```python
ARDUINO_PORT = "COM3"
```

- Windows: `COM3`, `COM4`, etc.
- Linux: `/dev/ttyUSB0` ou `/dev/ttyACM0`

## 4) Como usar

Execute `main.py`.

Menu:
1. **Cadastrar rosto** (salva imagens no diretório `dataset/nome_da_pessoa`)
2. **Treinar modelo** (gera `modelo_lbph.yml` e `labels.txt`)
3. **Iniciar reconhecimento** (se reconhecer, envia `ABRIR` ao Arduino)

## 5) Fluxo recomendado

1. Cadastre 1 pessoa (30 fotos).
2. Treine o modelo.
3. Inicie o reconhecimento.
4. Teste com boa iluminação e câmera estável.

## 6) Código Arduino

Use `arduino_portao.ino` no Arduino IDE e ajuste o pino do relé conforme seu circuito.

## 7) Observações

- Este projeto é didático (iniciante), não é segurança de nível profissional.
- O limiar de reconhecimento (`limiar = 60`) pode precisar ajuste no seu ambiente.
- Sem Arduino conectado, o programa apenas simula a abertura no terminal.
