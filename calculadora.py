import tkinter as tk

class DraggableObject:
    def __init__(self, canvas, x, y, text):
        self.canvas = canvas
        self.text = text
        self.id = canvas.create_rectangle(x, y, x + 100, y + 50, fill="#ffefd5", outline="#8b4513", width=2)
        self.text_id = canvas.create_text(x + 50, y + 25, text=text, font=("Helvetica", 12, "bold"))
        self.canvas.tag_bind(self.id, '<ButtonPress-1>', self.on_start)
        self.canvas.tag_bind(self.id, '<B1-Motion>', self.on_drag)
        self.canvas.tag_bind(self.id, '<ButtonPress-3>', self.on_right_click)
        self.canvas.tag_bind(self.text_id, '<ButtonPress-1>', self.on_start)
        self.canvas.tag_bind(self.text_id, '<B1-Motion>', self.on_drag)
        self.canvas.tag_bind(self.text_id, '<ButtonPress-3>', self.on_right_click)
        self.output_connections = []
        self.input_connections = []
        self.dragging_connection = False
        self.start_x = None
        self.start_y = None
        self.temp_line = None

    def on_start(self, event):
        self.x = event.x
        self.y = event.y

    def on_drag(self, event):
        dx = event.x - self.x
        dy = event.y - self.y
        self.canvas.move(self.id, dx, dy)
        self.canvas.move(self.text_id, dx, dy)
        self.x = event.x
        self.y = event.y
        self.update_connections()

    def on_right_click(self, event):
        self.dragging_connection = True
        self.start_x = event.x
        self.start_y = event.y
        self.temp_line = self.canvas.create_line(self.start_x, self.start_y, event.x, event.y, dash=(2, 2), fill="#0000ff")
        self.canvas.bind('<Motion>', self.on_drag_connection)
        self.canvas.bind('<ButtonRelease-3>', self.on_release_connection)

    def on_drag_connection(self, event):
        if self.dragging_connection and self.temp_line:
            self.canvas.coords(self.temp_line, self.start_x, self.start_y, event.x, event.y)

    def on_release_connection(self, event):
        self.dragging_connection = False
        self.canvas.delete(self.temp_line)
        self.temp_line = None
        self.canvas.unbind('<Motion>')
        self.canvas.unbind('<ButtonRelease-3>')

        target = self.canvas.find_closest(event.x, event.y)[0]
        for obj in app.objects:
            if (obj.id == target or obj.text_id == target) and obj != self:
                app.create_connection(self, obj)
                break

    def add_output_connection(self, line, target):
        self.output_connections.append((line, target))
        target.add_input_connection(line, self)

    def add_input_connection(self, line, source):
        self.input_connections.append((line, source))

    def update_connections(self):
        for line, target in self.output_connections:
            self.canvas.coords(line,
                               self.canvas.coords(self.id)[2], (self.canvas.coords(self.id)[1] + self.canvas.coords(self.id)[3]) / 2,
                               self.canvas.coords(target.id)[0], (self.canvas.coords(target.id)[1] + self.canvas.coords(target.id)[3]) / 2)
        for line, source in self.input_connections:
            self.canvas.coords(line,
                               self.canvas.coords(source.id)[2], (self.canvas.coords(source.id)[1] + self.canvas.coords(source.id)[3]) / 2,
                               self.canvas.coords(self.id)[0], (self.canvas.coords(self.id)[1] + self.canvas.coords(self.id)[3]) / 2)

class NumericalObject(DraggableObject):
    def __init__(self, canvas, x, y, value=0):
        super().__init__(canvas, x, y, str(value))
        self.value = value
        self.canvas.tag_bind(self.text_id, '<Double-1>', self.on_double_click)

    def on_double_click(self, event):
        self.canvas.itemconfig(self.text_id, state='hidden')
        self.entry = tk.Entry(self.canvas, font=("Helvetica", 12))
        self.entry.place(x=event.x, y=event.y)
        self.entry.bind('<Return>', self.update_value)

    def update_value(self, event):
        try:
            self.value = float(self.entry.get())
            self.canvas.itemconfig(self.text_id, text=str(self.value))
            self.update_connections()  # Notify connected objects to update
        except ValueError:
            pass
        self.canvas.itemconfig(self.text_id, state='normal')
        self.entry.destroy()

        # Notify connected OperatorObjects to recalculate
        for line, target in self.output_connections:
            if isinstance(target, OperatorObject):
                target.recalculate()

class OperatorObject(DraggableObject):
    def __init__(self, canvas, x, y, operator='+'):
        super().__init__(canvas, x, y, operator)
        self.operator = operator
        self.input_sources = []
        self.input_connections = []  # To store input connections
        self.output_connections = []  # To store output connections
        self.input_values = []  # To store input values
        self.canvas.tag_bind(self.text_id, '<Double-1>', self.show_operator_menu)
        

    def recalculate(self):
        # Obtener los valores de entrada
        self.input_values = [input_obj.value for line, input_obj in self.input_connections if hasattr(input_obj, 'value')]
        # Calcular el resultado
        result = self.calculate()
        self.value = result 

        # Actualizar los resultados en los objetos conectados
        for line, target in self.output_connections:
            if isinstance(target, ResultObject):
                target.update_result(result)
            elif isinstance(target, OperatorObject):
                target.update_input_values()  # Asegúrate de recalcular los operadores conectados


    def show_operator_menu(self, event):
        self.operator_menu = tk.Menu(self.canvas, tearoff=0)
        self.operator_menu.add_command(label="+", command=lambda: self.set_operator('+'))
        self.operator_menu.add_command(label="-", command=lambda: self.set_operator('-'))
        self.operator_menu.add_command(label="*", command=lambda: self.set_operator('*'))
        self.operator_menu.add_command(label="/", command=lambda: self.set_operator('/'))
        self.operator_menu.post(event.x_root, event.y_root)

    def set_operator(self, operator):
        self.operator = operator
        self.canvas.itemconfig(self.text_id, text=self.operator)
        self.recalculate()  # Use the correct method

    def update_input_values(self):
        self.input_values = [source.value for line, source in self.input_connections if hasattr(source, 'value')]
        self.recalculate()


    def update_results(self):
        result = self.calculate()
        for line, target in self.output_connections:
            if isinstance(target, ResultObject):
                target.update_result(result)
            elif isinstance(target, OperatorObject):
                target.update_input_values()

    def calculate(self):
        if not self.input_values:
            return 'Error'
        if self.operator == '+':
            return sum(self.input_values)
        elif self.operator == '-':
            return self.input_values[0] - sum(self.input_values[1:])
        elif self.operator == '*':
            result = 1
            for value in self.input_values:
                result *= value
            return result
        elif self.operator == '/':
            result = self.input_values[0]
            try:
                for value in self.input_values[1:]:
                    result /= value
            except ZeroDivisionError:
                return 'Error'
            return result
        return 'Error'
    

    def add_input_connection(self, line, source):
        super().add_input_connection(line, source)
        if source not in self.input_sources:
            self.input_sources.append((line, source))
        self.update_input_values()
        
class ResultObject(DraggableObject):
    def __init__(self, canvas, x, y):
        super().__init__(canvas, x, y, 'Result')
        self.value = 0

    def update_result(self, value):
        self.value = value
        self.canvas.itemconfig(self.text_id, text=str(value), fill="#ff4500", font=("Helvetica", 12, "bold"))
        self.update_connections() # Notify connected objects to update

    def update_connections(self):
        super().update_connections()
        for line, target in self.output_connections:
            if isinstance(target, OperatorObject):
                target.recalculate()
            elif isinstance(target, ResultObject):
                target.update_result(self.value)

class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CANVAS CALCULADORA")
        self.configure(bg="#154360")
        self.canvas = tk.Canvas(self, width=800, height=600, bg='#f2f4f4')
        self.canvas.pack(padx=20, pady=20)
        self.objects = []
        self.create_menu()
        self.create_buttons()
        
    def create_menu(self):
        menubar = tk.Menu(self, bd=2, relief="solid")  # Añadir borde al menubar
        self.config(menu=menubar)

        object_menu = tk.Menu(menubar, tearoff=0, bd=2, relief="solid")  # Añadir borde al object_menu
        menubar.add_cascade(label="ELEGIR OBJETOS", menu=object_menu)
        
        object_menu.add_command(label="AÑADIR NÚMERO", command=self.add_numerical_object, foreground="#FFFFFF", background="#154360", font=("Helvetica", 10, "bold"))
        object_menu.add_separator()
        object_menu.add_command(label="AÑADIR OPERACIÓN", command=self.add_operator_object, foreground="#FFFFFF", background="#154360", font=("Helvetica", 10, "bold"))
        object_menu.add_separator()
        object_menu.add_command(label="AÑADIR RESULTADO", command=self.add_result_object, foreground="#FFFFFF", background="#154360", font=("Helvetica", 10, "bold"))
        object_menu.add_separator() 

    
    def create_buttons(self):
        self.buttons_frame = tk.Frame(self, padx=25, pady=25, bg='#0b5345')
        self.buttons_frame.pack(side=tk.BOTTOM, fill=tk.X)

        self.delete_mode_button = tk.Button(self.buttons_frame, text="ELIMINAR BLOQUE", command=self.toggle_delete_mode, bg='#ff6347', fg='white', font=("Helvetica", 15, "bold"))
        self.delete_mode_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.delete_line_button = tk.Button(self.buttons_frame, text="ELIMINAR LINEA", command=self.toggle_delete_line_mode, bg='#ff6347', fg='white', font=("Helvetica", 15, "bold"))
        self.delete_line_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.exit_button = tk.Button(self.buttons_frame, text="SALIR", command=self.quit, bg='#8b0000', fg='white', font=("Helvetica", 15, "bold"))
        self.exit_button.pack(side=tk.RIGHT, padx=5, pady=5)

        self.clear_button = tk.Button(self.buttons_frame, text="Limpiar", command=self.clear_canvas, bg='#ff6347', fg='white', font=("Helvetica", 15, "bold"))
        self.clear_button.pack(side=tk.RIGHT, padx=5, pady=5)

    def update_canvas(self):
        for obj in self.objects:
            if isinstance(obj, OperatorObject):
                obj.recalculate()

    def toggle_delete_mode(self):
        self.delete_mode = not getattr(self, 'delete_mode', False)
        self.delete_line_mode = False
        self.canvas.bind('<Button-1>', self.delete_block if self.delete_mode else lambda e: None)
        self.canvas.config(cursor="cross" if self.delete_mode else "")

    def toggle_delete_line_mode(self):
        self.delete_line_mode = not getattr(self, 'delete_line_mode', False)
        self.delete_mode = False
        self.canvas.bind('<Button-1>', self.delete_line if self.delete_line_mode else lambda e: None)
        self.canvas.config(cursor="cross" if self.delete_line_mode else "")

    def delete_block(self, event):
        target = self.canvas.find_closest(event.x, event.y)[0]
        for obj in self.objects:
            if obj.id == target or obj.text_id == target:
                for line, target in obj.output_connections:
                    self.canvas.delete(line)
                for line, source in obj.input_connections:
                    self.canvas.delete(line)
                self.canvas.delete(obj.id)
                self.canvas.delete(obj.text_id)
                self.objects.remove(obj)
                break

    def delete_line(self, event):
        target = self.canvas.find_closest(event.x, event.y)[0]
        for obj in self.objects:
            for line, target_obj in obj.output_connections:
                if line == target:
                    # Eliminar la línea de conexión
                    self.canvas.delete(line)
                    obj.output_connections.remove((line, target_obj))
                    target_obj.input_connections = [(l, s) for l, s in target_obj.input_connections if l != line]
                    
                    # Recalcular el operador y actualizar resultados si es necesario
                    if isinstance(target_obj, OperatorObject):
                        target_obj.recalculate()
                    elif isinstance(target_obj, ResultObject):
                        # Actualizar el resultado si es necesario
                        target_obj.update_result(target_obj.value)
                    
                    break

    def add_numerical_object(self):
        num_obj = NumericalObject(self.canvas, 100, 100, 0)
        self.objects.append(num_obj)

    def add_operator_object(self):
        op_obj = OperatorObject(self.canvas, 200, 100, '+')
        self.objects.append(op_obj)

    def add_result_object(self):
        res_obj = ResultObject(self.canvas, 300, 100)
        self.objects.append(res_obj)
        
    def create_connection(self, obj_from, obj_to):
        if isinstance(obj_from, (NumericalObject, ResultObject)) and isinstance(obj_to, (OperatorObject, ResultObject)):
            self._create_line(obj_from, obj_to)
            if isinstance(obj_to, OperatorObject):
                obj_to.update_input_values()
        elif isinstance(obj_from, OperatorObject) and isinstance(obj_to, (OperatorObject, ResultObject)):
            self._create_line(obj_from, obj_to)
            if isinstance(obj_to, OperatorObject):
                obj_to.update_input_values()
            if isinstance(obj_to, ResultObject):
                obj_from.recalculate()

    def _create_line(self, obj_from, obj_to):
        line = self.canvas.create_line(self.canvas.coords(obj_from.id)[2], (self.canvas.coords(obj_from.id)[1] + self.canvas.coords(obj_from.id)[3]) / 2,
                                       self.canvas.coords(obj_to.id)[0], (self.canvas.coords(obj_to.id)[1] + self.canvas.coords(obj_to.id)[3]) / 2, fill="#0000ff", width=2)
        obj_from.add_output_connection(line, obj_to)

    def clear_canvas(self):
        self.canvas.delete('all')
        self.objects.clear()
    
if __name__ == "__main__":
    app = Application()
    app.mainloop()
