import os
import cv2
import numpy as np
import serial
import time

# ---------- Configurações básicas ----------
DATASET_DIR = "dataset"
MODEL_FILE = "modelo_lbph.yml"
LABELS_FILE = "labels.txt"
CASCADE_FILE = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"

# Serial do Arduino (troque para a porta correta no seu PC)
ARDUINO_PORT = "COM3"  # Exemplo Windows: COM3 | Linux: /dev/ttyUSB0
BAUD_RATE = 9600

# Quantidade de fotos por pessoa no cadastro
NUM_FOTOS_CADASTRO = 30


# ---------- Utilitários ----------
def garantir_pastas():
    os.makedirs(DATASET_DIR, exist_ok=True)


def salvar_labels(mapa):
    with open(LABELS_FILE, "w", encoding="utf-8") as f:
        for nome, idx in mapa.items():
            f.write(f"{idx};{nome}\n")


def carregar_labels():
    if not os.path.exists(LABELS_FILE):
        return {}

    mapa = {}
    with open(LABELS_FILE, "r", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha:
                continue
            idx, nome = linha.split(";", 1)
            mapa[nome] = int(idx)
    return mapa


def abrir_arduino():
    """Tenta abrir a serial com o Arduino. Se não conseguir, retorna None."""
    try:
        arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)  # tempo para o Arduino reiniciar
        print(f"Arduino conectado em {ARDUINO_PORT}")
        return arduino
    except Exception as e:
        print("Aviso: não foi possível conectar no Arduino.")
        print("Erro:", e)
        return None


def enviar_comando_abrir(arduino):
    """Envia comando para abrir o portão."""
    if arduino is None:
        print("[SIMULAÇÃO] Portão abriria agora.")
        return

    arduino.write(b"ABRIR\n")
    print("Comando ABRIR enviado ao Arduino.")


# ---------- Cadastro facial ----------
def cadastrar_rosto(nome):
    garantir_pastas()

    detector = cv2.CascadeClassifier(CASCADE_FILE)
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Não foi possível abrir a câmera.")
        return

    pasta_pessoa = os.path.join(DATASET_DIR, nome)
    os.makedirs(pasta_pessoa, exist_ok=True)

    contador = 0
    print("\nCadastro iniciado!")
    print("Olhe para a câmera. Pressione Q para sair.")

    while True:
        ok, frame = camera.read()
        if not ok:
            break

        cinza = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(cinza, scaleFactor=1.2, minNeighbors=5)

        for (x, y, w, h) in faces:
            rosto = cinza[y:y + h, x:x + w]
            rosto = cv2.resize(rosto, (200, 200))

            nome_arquivo = os.path.join(pasta_pessoa, f"{contador:03d}.jpg")
            cv2.imwrite(nome_arquivo, rosto)
            contador += 1

            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, f"Capturas: {contador}/{NUM_FOTOS_CADASTRO}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

            # captura um rosto por frame
            break

        cv2.imshow("Cadastro Facial", frame)

        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord('q') or contador >= NUM_FOTOS_CADASTRO:
            break

    camera.release()
    cv2.destroyAllWindows()

    print(f"Cadastro finalizado. {contador} imagens salvas para {nome}.")


# ---------- Treinamento ----------
def treinar_modelo():
    garantir_pastas()

    if not hasattr(cv2, "face"):
        print("Seu OpenCV não possui o módulo cv2.face.")
        print("Instale: pip install opencv-contrib-python")
        return False

    labels_map = carregar_labels()
    proximo_id = max(labels_map.values(), default=-1) + 1

    faces_treino = []
    ids_treino = []

    for nome in sorted(os.listdir(DATASET_DIR)):
        caminho_pessoa = os.path.join(DATASET_DIR, nome)
        if not os.path.isdir(caminho_pessoa):
            continue

        if nome not in labels_map:
            labels_map[nome] = proximo_id
            proximo_id += 1

        person_id = labels_map[nome]

        for arq in os.listdir(caminho_pessoa):
            if arq.lower().endswith((".jpg", ".jpeg", ".png")):
                caminho_img = os.path.join(caminho_pessoa, arq)
                img = cv2.imread(caminho_img, cv2.IMREAD_GRAYSCALE)
                if img is None:
                    continue
                faces_treino.append(img)
                ids_treino.append(person_id)

    if len(faces_treino) == 0:
        print("Nenhuma imagem encontrada para treino.")
        return False

    reconhecedor = cv2.face.LBPHFaceRecognizer_create()
    reconhecedor.train(faces_treino, np.array(ids_treino))
    reconhecedor.save(MODEL_FILE)

    salvar_labels(labels_map)

    print("Treinamento concluído com sucesso!")
    print(f"Modelo salvo em: {MODEL_FILE}")
    return True


# ---------- Reconhecimento / Portaria ----------
def iniciar_portaria_virtual():
    if not os.path.exists(MODEL_FILE):
        print("Modelo não encontrado. Faça treino primeiro.")
        return

    labels_map = carregar_labels()
    id_para_nome = {idx: nome for nome, idx in labels_map.items()}

    if not hasattr(cv2, "face"):
        print("Seu OpenCV não possui o módulo cv2.face.")
        return

    reconhecedor = cv2.face.LBPHFaceRecognizer_create()
    reconhecedor.read(MODEL_FILE)

    detector = cv2.CascadeClassifier(CASCADE_FILE)
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("Não foi possível abrir a câmera.")
        return

    arduino = abrir_arduino()

    print("\nPortaria virtual iniciada. Pressione Q para sair.")

    while True:
        ok, frame = camera.read()
        if not ok:
            break

        cinza = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(cinza, scaleFactor=1.2, minNeighbors=5)

        for (x, y, w, h) in faces:
            rosto = cinza[y:y + h, x:x + w]
            rosto = cv2.resize(rosto, (200, 200))

            person_id, confianca = reconhecedor.predict(rosto)

            # No LBPH: quanto menor a confiança, melhor.
            # Ajuste este limiar conforme seus testes.
            limiar = 60

            if confianca < limiar and person_id in id_para_nome:
                nome = id_para_nome[person_id]
                texto = f"{nome} | Acesso liberado"
                cor = (0, 255, 0)

                enviar_comando_abrir(arduino)
                time.sleep(2)
            else:
                texto = "Desconhecido | Acesso negado"
                cor = (0, 0, 255)

            cv2.rectangle(frame, (x, y), (x + w, y + h), cor, 2)
            cv2.putText(frame, f"{texto} ({confianca:.1f})", (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, cor, 2)

        cv2.imshow("Portaria Virtual", frame)

        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord('q'):
            break

    camera.release()
    cv2.destroyAllWindows()

    if arduino is not None:
        arduino.close()


# ---------- Menu ----------
def menu():
    while True:
        print("\n=== PORTARIA VIRTUAL (INICIANTE) ===")
        print("1 - Cadastrar rosto")
        print("2 - Treinar modelo")
        print("3 - Iniciar reconhecimento (abrir portão)")
        print("0 - Sair")

        opcao = input("Escolha: ").strip()

        if opcao == "1":
            nome = input("Nome da pessoa: ").strip()
            if nome:
                cadastrar_rosto(nome)
            else:
                print("Nome inválido.")
        elif opcao == "2":
            treinar_modelo()
        elif opcao == "3":
            iniciar_portaria_virtual()
        elif opcao == "0":
            print("Encerrando...")
            break
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    menu()
