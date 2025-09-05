import kivy

from kivy.app import App
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.gridlayout import GridLayout
from kivy.uix.screenmanager import *
from kivy.uix.modalview import ModalView
from kivy.animation import Animation
from kivy.uix.floatlayout import FloatLayout 
from kivy.clock import Clock

import socket
import time
from kivy.utils import platform
if platform == 'android':
    from jnius import autoclass
    from plyer import wifi
    BluetoothAdapter = autoclass('android.bluetooth.BluetoothAdapter')
    BluetoothDevice = autoclass('android.bluetooth.BluetoothDevice')
    BluetoothSocket = autoclass('android.bluetooth.BluetoothSocket')
    UUID = autoclass('java.util.UUID')



class MyApp(App):
    def build(self):
        ScrManager = ScreenManager(transition = FadeTransition())
        screens = [Menu(), Devices(), Controler()]
        for i in screens:
            ScrManager.add_widget(i)
        if platform == 'android':
            from android import mActivity
            from android.runnable import run_on_ui_thread
            
            @run_on_ui_thread
            def on_pause():
                return True
                
            @run_on_ui_thread  
            def on_resume():
                pass
        return ScrManager

class Menu(Screen):
    def __init__(self, name="Menu"):
        super(Menu, self).__init__(name=name)
        obj = [
            Button(text = "Подключиться", size_hint = (1, 0.6)),
            Button(text = "Настройки", size_hint = (1, 0.6)),
            Button(text = "Выход", size_hint = (1, 0.2))
        ]
        layout = BoxLayout(orientation = "vertical")
        for i in obj:
            layout.add_widget(i)
        self.add_widget(layout)
        obj[0].on_release = self.toConnect
        obj[2].bind(on_release = lambda x:App.get_running_app().stop())
    
    def toConnect(self):
        self.manager.transition.direction = "right"
        self.manager.current = "device"

class Devices(Screen):
    def __init__(self, name="device"):
        super(Devices, self).__init__(name=name)
        obj = [
            Button(text = "Устройство"),
            Button(text = "Назад")
        ]
        layout = BoxLayout()
        for i in obj:
            layout.add_widget(i)
        self.add_widget(layout)
        obj[1].on_release = self.goBack
        obj[0].on_release = self.next

    def next(self):
        self.manager.transition.direction = "right"
        self.manager.current = "Control"

    def goBack(self):
        self.manager.transition.direction = "left"
        self.manager.current = "Menu"

class Controler(Screen):
    def __init__(self, name="Control"):
        super(Controler, self).__init__(name=name)
        self.connection_type = None
        self.wifi_socket = None
        self.bt_socket = None
        self.connection_check_timer = None 
        if platform == 'android':
            self.request_android_permissions()

        main_layout = BoxLayout(orientation='vertical')
        
        connection = Button(text='Выбрать способ подключения', size_hint=(1, 0.35))
        main_layout.add_widget(connection)

        float_layout = FloatLayout()

        self.light_button = Button(text='Свет',
            size_hint=(None, None),
            size=(70, 70),
            pos_hint={'center_x': 0.5, 'center_y': 0.5},
            background_normal='',
            background_color=(0.5, 0.5, 0.5, 1))
        
        back = Button(text='Назад',
            size_hint=(None, None),
            size=(100, 50), 
            pos_hint={'right': 0.95, 'y': 0.05})
        
        left = Button(text='<',
            size_hint=(None, None),
            size=(60, 60), 
            pos_hint={'center_x': 0.35, 'center_y': 0.5})
        
        right = Button(text='>',
            size_hint=(None, None),
            size=(60, 60), 
            pos_hint={'center_x': 0.65, 'center_y': 0.5})
        
        top = Button(text='^',
            size_hint=(None, None),
            size=(60, 60), 
            pos_hint={'center_x': 0.5, 'center_y': 0.65})
        
        down = Button(text='v',
            size_hint=(None, None),
            size=(60, 60), 
            pos_hint={'center_x': 0.5, 'center_y': 0.35})
        
        float_layout.add_widget(left)
        float_layout.add_widget(right)
        float_layout.add_widget(top)
        float_layout.add_widget(down)
        float_layout.add_widget(back)
        float_layout.add_widget(self.light_button)

        main_layout.add_widget(float_layout)
        
        self.add_widget(main_layout)
        
        connection.on_release = self.show_connection_options
        back.on_release = self.goBack

        self.light_button.bind(on_press=self.highlight_light_button, on_release=self.unhighlight_light_button)
        self.light_button.bind(on_release=self.toggle_light)  

        self.light_state = False
        
        self.light_button.bind(
            on_press=self.highlight_light_button,
            on_release=lambda instance: [self.unhighlight_light_button(instance), self.toggle_light(instance)]
        )
        left.bind(on_press=lambda x: self.send_command('LEFT'))
        right.bind(on_press=lambda x: self.send_command('RIGHT'))
        top.bind(on_press=lambda x: self.send_command('FORWARD'))
        down.bind(on_press=lambda x: self.send_command('BACKWARD'))

    def request_android_permissions(self):
        try:
            from android.permissions import request_permissions, Permission
            permissions = [
                Permission.INTERNET,
                Permission.ACCESS_WIFI_STATE,
                Permission.ACCESS_NETWORK_STATE,
                Permission.BLUETOOTH,
                Permission.BLUETOOTH_ADMIN,
                Permission.ACCESS_COARSE_LOCATION,
                Permission.ACCESS_FINE_LOCATION,
                Permission.BLUETOOTH_CONNECT,
                Permission.BLUETOOTH_SCAN
            ]
            request_permissions(permissions)
        except Exception as e:
            print(f"Ошибка запроса разрешений: {e}")

    def goBack(self):
        self.manager.transition.direction = "left"
        self.manager.current = "device"

    def highlight_light_button(self, instance):
        instance.background_color = (0.7, 0.7, 0.7, 1)
    
    def unhighlight_light_button(self, instance):
        if self.light_state:
            instance.background_color = (0.2, 0.6, 1, 1)
        else:
            instance.background_color = (0.5, 0.5, 0.5, 1)
    
    def toggle_light(self, instance):
        self.light_state = not self.light_state

        if self.light_state:
            command = 'LIGHT_ON'
            instance.background_color = (0.2, 0.6, 1, 1)
            instance.text = 'Свет ВКЛ'
            print("Включаем свет")
        else:
            command = 'LIGHT_OFF' 
            instance.background_color = (0.5, 0.5, 0.5, 1)
            instance.text = 'Свет ВЫКЛ'
            print("Выключаем свет")

        success = self.send_command(command)

        # Если команда не дошла - ВОЗВРАЩАЕМ состояние кнопки
        if not success:
            self.light_state = not self.light_state
            if self.light_state:
                instance.background_color = (0.5, 0.5, 0.5, 1)
                instance.text = 'Свет ВЫКЛ'
            else:
                instance.background_color = (0.2, 0.6, 1, 1)
                instance.text = 'Свет ВКЛ'
            print("Ошибка отправки команды, состояние отменено")

    def send_command(self, command):
        if not self.connection_type:
            print("Ошибка: не выбран способ подключения")
            return False
            
        try:
            if self.connection_type == 'Wi-Fi':
                return self._send_wifi_command(command)
            elif self.connection_type == 'Bluetooth':
                return self._send_bluetooth_command(command)
        except Exception as e:
            print(f"Ошибка при отправке команды: {e}")
            return False

    def _send_wifi_command(self, command):
        max_retries = 2
        
        for attempt in range(max_retries):
            try:
                if self.wifi_socket is None:
                    self.wifi_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    self.wifi_socket.settimeout(5.0)
                    self.wifi_socket.connect(('192.168.4.1', 80))
                    print("Wi-Fi соединение установлено")
                
                try:
                    self.wifi_socket.send(b'PING')
                except:
                    print("Соединение разорвано, переподключаемся...")
                    self.wifi_socket = None
                    continue
                
                self.wifi_socket.sendall((command + '\n').encode('utf-8'))
                
                response = self.wifi_socket.recv(1024).decode('utf-8').strip()
                print(f"Wi-Fi ответ: {response}")
                
                return True
                
            except socket.timeout:
                print("Таймаут Wi-Fi соединения")
                if self.wifi_socket:
                    self.wifi_socket.close()
                    self.wifi_socket = None
                
            except Exception as e:
                print(f"Ошибка Wi-Fi (попытка {attempt + 1}): {e}")
                if self.wifi_socket:
                    self.wifi_socket.close()
                    self.wifi_socket = None
                
                if attempt == max_retries - 1:
                    return False
                time.sleep(0.1)
        
        return False

    def _send_bluetooth_command(self, command):
        if platform != 'android':
            print("Bluetooth доступен только на Android")
            return False

        try:
            if self.bt_socket is None:
                BluetoothAdapter = autoclass('android.bluetooth.BluetoothAdapter')
                BluetoothDevice = autoclass('android.bluetooth.BluetoothDevice')
                BluetoothSocket = autoclass('android.bluetooth.BluetoothSocket')
                UUID = autoclass('java.util.UUID')

                adapter = BluetoothAdapter.getDefaultAdapter()
                if adapter is None:
                    print("Bluetooth не поддерживается")
                    return False

                if not adapter.isEnabled():
                    print("Bluetooth выключен")
                    return False

                # Ищем устройство
                paired_devices = adapter.getBondedDevices()
                target_device = None

                for device in paired_devices:
                    if device.getName() == "ESP32_Robot":
                        target_device = device
                        break
                    
                if target_device is None:
                    print("ESP32_Robot не найден в сопряженных устройствах")
                    return False

                # Создаем socket
                uuid = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB")  # Standard SerialPortService ID
                self.bt_socket = target_device.createRfcommSocketToServiceRecord(uuid)

                # Подключаемся
                self.bt_socket.connect()
                print("Bluetooth подключен")

            # Отправляем команду
            output_stream = self.bt_socket.getOutputStream()
            output_stream.write((command + '\n').encode('utf-8'))
            output_stream.flush()

            print(f"Команда {command} отправлена по Bluetooth")
            return True

        except Exception as e:
            print(f"Ошибка Bluetooth: {e}")
            if self.bt_socket:
                try:
                    self.bt_socket.close()
                except:
                    pass
                self.bt_socket = None
            return False

    def is_connected_to_esp_wifi(self):
        if platform != 'android':
            try:
                test_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                test_socket.settimeout(1)
                test_socket.connect(('192.168.4.1', 80))
                test_socket.close()
                return True
            except:
                return False

        try:
            from jnius import cast
            Context = autoclass('android.content.Context')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            context = PythonActivity.mActivity

            wifi_manager = cast('android.net.wifi.WifiManager', 
                            context.getSystemService(Context.WIFI_SERVICE))

            if wifi_manager is None:
                return False

            wifi_info = wifi_manager.getConnectionInfo()
            if wifi_info is None:
                return False

            ssid = wifi_info.getSSID().replace('"', '')
            return ssid == 'ESP32_Robot'

        except Exception as e:
            print(f"Ошибка проверки Wi-Fi: {e}")
            return False

    def is_bluetooth_available(self):
        if platform != 'android':
            return False

        try:
            BluetoothAdapter = autoclass('android.bluetooth.BluetoothAdapter')
            adapter = BluetoothAdapter.getDefaultAdapter()

            if adapter is None:
                return False

            return adapter.isEnabled()

        except Exception as e:
            print(f"Ошибка проверки Bluetooth: {e}")
            return False

    def show_connection_options(self, instance=None):
        modal = ModalView(size_hint=(1, 0.4), 
                        pos_hint={'x': 0, 'y': 0},
                        background_color=(0.9, 0.9, 0.9, 1),
                        overlay_color=(0, 0, 0, 0.5))
        
        options_box = BoxLayout(orientation='vertical',
                            spacing=10,
                            padding=10)
        
        wifi_connected = self.is_connected_to_esp_wifi()
        wifi_text = "Wi-Fi" if wifi_connected else "Wi-Fi (не подключено)"
        wifi_color = (0.2, 0.6, 1, 1) if wifi_connected else (0.7, 0.7, 0.7, 1)
        wifi_btn = Button(text=wifi_text,
                        background_normal='',
                        background_color=wifi_color,
                        disabled=not wifi_connected)
        
        bt_available = self.is_bluetooth_available()
        bt_text = "Bluetooth" if bt_available else "Bluetooth (не подключено)"
        bt_color = (0.4, 0.8, 0.4, 1) if bt_available else (0.7, 0.7, 0.7, 1)
        bluetooth_btn = Button(text=bt_text,
                            background_normal='',
                            background_color=bt_color,
                            disabled=not bt_available)
        
        cancel_btn = Button(text='Отмена',
                        size_hint=(1, 0.4),
                        background_normal='',
                        background_color=(0.8, 0.2, 0.2, 1))
        
        if wifi_connected:
            wifi_btn.bind(on_release=lambda x: self.select_connection('Wi-Fi', modal))
        if bt_available:
            bluetooth_btn.bind(on_release=lambda x: self.select_connection('Bluetooth', modal))
        cancel_btn.bind(on_release=modal.dismiss)
        
        options_box.add_widget(wifi_btn)
        options_box.add_widget(bluetooth_btn)
        options_box.add_widget(cancel_btn)
        
        modal.add_widget(options_box)
        
        modal.opacity = 0
        modal.open()
        anim = Animation(opacity=1, duration=0.3)
        anim.start(modal)
    
    def select_connection(self, method, modal):
        if method == 'Wi-Fi' and not self.is_connected_to_esp_wifi():
            print("Подключитесь к Wi-Fi сети ESP32_Robot")
            modal.dismiss()
            return
            
        if method == 'Bluetooth' and not self.is_bluetooth_available():
            print("Включите Bluetooth или предоставьте разрешения")
            modal.dismiss()
            return
        
        self.connection_type = method
        print(f"Выбран способ подключения: {method}")
        
        self.start_connection_monitor()
        modal.dismiss()

    def start_connection_monitor(self):
        if self.connection_check_timer is None:
            self.connection_check_timer = Clock.schedule_interval(self.check_connections, 10)

    def check_connections(self, dt):
        if self.connection_type == 'Wi-Fi' and self.wifi_socket:
            try:
                self.wifi_socket.settimeout(0.1)
                self.wifi_socket.send(b'')
            except:
                print("Wi-Fi соединение неактивно, переподключаемся...")
                if self.wifi_socket:
                    self.wifi_socket.close()
                    self.wifi_socket = None
        
        elif self.connection_type == 'Bluetooth' and self.bt_socket:
            try:
                pass
            except:
                if self.bt_socket:
                    self.bt_socket.close()
                    self.bt_socket = None

    def disconnect_all(self):
        if self.connection_check_timer:
            self.connection_check_timer.cancel()
            self.connection_check_timer = None
        
        if self.wifi_socket:
            try:
                self.wifi_socket.close()
            except:
                pass
            self.wifi_socket = None
        
        if self.bt_socket:
            try:
                self.bt_socket.close()
            except:
                pass
            self.bt_socket = None
        
        print("Все соединения закрыты")

if __name__ == "__main__":
    MyApp().run()
