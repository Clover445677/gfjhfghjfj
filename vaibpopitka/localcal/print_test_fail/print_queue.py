import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
import threading
import time
import queue
import os
import winsound
import requests

# Требуется установить библиотеку requests для отправки G-code (проверьте подключение Flashforge AD5X)
# Данные о принтере (IP-адрес)
printer_ip = "192.168.1.4"

# Класс для управления очередью печати
class PrintQueueApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Полуавтоматическая очередь печати для Flashforge AD5X")
        self.queue = queue.Queue()
        self.printing = False
        self.status_var = tk.StringVar()
        self.progress_var = tk.IntVar()
        self.time_remaining_var = tk.StringVar()
        
        # Создаем основные элементы интерфейса
        self.create_widgets()
        
        # Запускаем поток для проверки статуса принтера
        self.status_thread = threading.Thread(target=self.check_printer_status)
        self.status_thread.daemon = True
        self.status_thread.start()
    
    def create_widgets(self):
        # Список доступных файлов
        self.available_files_frame = ttk.Frame(self.root)
        self.available_files_frame.pack(pady=5)
        
        ttk.Label(self.available_files_frame, text="Доступные файлы (.gcode):").pack(side=tk.LEFT)
        self.available_files = ttk.Combobox(self.available_files_frame, state="readonly")
        self.available_files.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Кнопка добавления файла
        ttk.Button(self.available_files_frame, text="Добавить файл", command=self.add_file).pack(side=tk.LEFT, padx=5)
        
        # Очередь печати
        self.queue_frame = ttk.Frame(self.root)
        self.queue_frame.pack(pady=5)
        
        ttk.Label(self.queue_frame, text="Очередь печати:").pack(side=tk.LEFT)
        self.queue_list = tk.Listbox(self.queue_frame, height=8, selectmode=tk.SINGLE)
        self.queue_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Кнопки управления очередью
        self.queue_controls_frame = ttk.Frame(self.queue_frame)
        self.queue_controls_frame.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(self.queue_controls_frame, text="Отправить первый файл", command=self.send_first_file).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.queue_controls_frame, text="Начать следующий", command=self.start_next).pack(side=tk.LEFT, padx=2)
        
        # Статусная панель
        self.status_frame = ttk.Frame(self.root)
        self.status_frame.pack(pady=5)
        
        ttk.Label(self.status_frame, text="Статус печати:").pack(side=tk.LEFT)
        status_label = ttk.Label(self.status_frame, textvariable=self.status_var, width=40)
        status_label.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(self.status_frame, text="Прогресс:").pack(side=tk.LEFT)
        progress_label = ttk.Label(self.status_frame, textvariable=self.progress_var, width=10)
        progress_label.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(self.status_frame, text="Оставшееся время:").pack(side=tk.LEFT)
        time_label = ttk.Label(self.status_frame, textvariable=self.time_remaining_var, width=20)
        time_label.pack(side=tk.LEFT, padx=5)
    
    def add_file(self):
        """Добавляет файл в очередь печати"""
        file_path = filedialog.askopenfilename(
            title="Выберите файл .gcode",
            filetypes=[("G-code files", "*.gcode"), ("All files", "*.*")]
        )
        if file_path and os.path.exists(file_path):
            self.queue.put(file_path)
            self.available_files["values"] = self.get_available_files()
            self.queue_list.insert(tk.END, os.path.basename(file_path))
            self.status_var.set("Файл добавлен в очередь")

    def get_available_files(self):
        """Возвращает список доступных .gcode файлов"""
        gcode_files = [f for f in os.listdir(os.getcwd()) if f.lower().endswith(".gcode")]
        return gcode_files
    
    def send_first_file(self):
        """Отправляет первый файл на принтер"""
        if not self.queue.empty():
            file_path = self.queue.get()
            self.status_var.set(f"Отправка файла: {os.path.basename(file_path)}")
            self.progress_var.set(0)
            self.time_remaining_var.set("0 сек")
            
            # Отправка на принтер (проверьте подключение Flashforge AD5X)
            try:
                # Здесь должен быть код для отправки G-code через HTTP API
                # Для Flashforge AD5X используйте прямой HTTP-POST к материнской плате
                # Пример запроса: POST http://192.168.1.4/print/with gcode
                # Данные: файл в формате base64
                # Важно: проверьте документацию Flashforge Cloud API
                response = requests.post(
                    f"http://{printer_ip}/print",
                    data={"file": open(file_path, "rb").read()}
                )
                if response.status_code == 200:
                    self.status_var.set("Файл отправлен на принтер")
                    self.printing = True
                    self.start_next()
                else:
                    self.status_var.set(f"Ошибка отправки: {response.text}")
            except Exception as e:
                self.status_var.set(f"Ошибка: {str(e)}")
    
    def start_next(self):
        """Начинает следующую печать"""
        if self.printing:
            self.printing = False
            self.status_var.set("Ожидание завершения печати...")
            self.progress_var.set(0)
            self.time_remaining_var.set("0 сек")
    
    def check_printer_status(self):
        """Постоянный опрос статуса принтера"""
        while True:
            try:
                # Проверка статуса принтера через HTTP API
                response = requests.get(f"http://{printer_ip}/status")
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "completed":
                        self.handle_printer_completion()
                        break
                time.sleep(2)
            except Exception as e:
                pass
    
    def handle_printer_completion(self):
        """Обработка завершения печати"""
        winsound.Beep(1000, 500)  # Звуковой сигнал
        self.status_var.set("Печать завершена")
        self.progress_var.set(100)
        self.time_remaining_var.set("0 сек")
        
        # Показать диалоговое окно
        tk.messagebox.showinfo(
            title="Печать завершена",
            message="Печать завершена. Снимите модель и нажмите OK"
        )
        
        # Начать следующую печать
        self.start_next()

# Запуск приложения
if __name__ == "__main__":
    root = tk.Tk()
    app = PrintQueueApp(root)
    root.geometry("600x400")
    root.mainloop()
    
# Инструкция по запуску
print("Инструкция по запуску: python print_queue.py")
print("После запуска приложения выберите файл .gcode и нажмите 'Добавить файл'")
print("Для начала печати нажмите 'Отправить первый файл'")
print("Для завершения печати после завершения процесса нажмите 'Начать следующий'")