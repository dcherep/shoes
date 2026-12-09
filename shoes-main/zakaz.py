from PySide6.QtWidgets import QWidget,QMessageBox,QHeaderView,QTableView,QPushButton
from PySide6.QtUiTools import QUiLoader
from PySide6.QtGui import QPixmap,QIcon,QStandardItemModel, QStandardItem
from sqlalchemy.orm import Session
from PySide6.QtCore import Qt, Signal
from datetime import date, timedelta
from models import create, engine,Tovars,Size,TovarItems,Orders,OrdersItems,User
from order_info import OrderInfo


class Zakaz(QWidget):
    #add = Signal(Tovars,Size,int,float)
    def __init__(self,main_window, parent=None):
        super().__init__(parent)
        self.main = main_window
        #загружаем UI
        loader = QUiLoader()
        self.ui = loader.load("zakaz.ui", self)
        #заголовок окна
        self.setWindowTitle('Заказы товаров')
        #логотип фирмы загружаем
        self.setWindowIcon(QIcon('Чудо Обувь.ico'))
        self.order_window = None
        self.orders = None

        #создаем модель  и привязываем ее к QTableView
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["ID","Дата","ФИО клиента"])
        self.ui.tableView.setModel(self.model)
        #настройка внешнего вида и выделения
        self.ui.tableView.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.ui.tableView.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.ui.tableView.clicked.connect(self.order_clicked)

        self.load_orders()
        self.ui.pushButton.clicked.connect(self.close)
        self.ui.pushButton_2.clicked.connect(self.add_order)

    #добавить новый заказ
    def add_order(self):
        with Session(engine) as db:
            user = db.query(User).first()
            new_order = Orders(date=date.today(), user_id=user.id)
            db.add(new_order)
            db.commit()
            db.refresh(new_order)

        if self.order_window is None:
            self.order_window = OrderInfo(self.main, self)
        self.order_window.show_window(new_order)

        self.load_orders()

    #удалить заказ
    def delete_order(self):
        but_del = self.sender()
        reply = QMessageBox.question(
            self, "Подтверждение", f"Удалить заказ № {but_del.order_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        with Session(engine) as db:
            db.query(OrdersItems).filter_by(order_id=but_del.order_id).delete()
            order = db.query(Orders).get(but_del.order_id)
            if order:
                db.delete(order)
            db.commit()
        self.load_orders()


    def order_clicked(self, index):
        #переходим к ячейке первого столбца (индекс 0) в выбранной строке,
        #так как именно в ячейку id мы положили объект order
        first_col_index=index.siblingAtColumn(0)
        #извлекаем объект Order по роли UserRole
        order = first_col_index.data(256)
        if order is not None:
            #если окно ещё не создано - создаём его
            if self.order_window is None:
                self.order_window = OrderInfo(self.main, self)
            self.order_window.show_window(order)

    #загрузим список заказов из базы
    def load_orders(self):
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["ID", "Дата", "ФИО клиента", ""])
        with Session(engine) as db:
            orders = db.query(Orders).order_by(Orders.id.desc()).all()
            for o in orders:
                #создаем ячейки таблицы
                id=QStandardItem(str(o.id))
                #сохраняем сам объект Order в первую ячейку (удобно при клике)
                id.setData(o, 256)
                date = QStandardItem(o.date.strftime("%d.%m.%Y"))
                user=QStandardItem(str(o.user))
                self.model.appendRow([id,date,user,QStandardItem()])

                but_del = QPushButton("Удалить")
                but_del.order_id = o.id
                but_del.clicked.connect(self.delete_order)

                row = self.model.rowCount() - 1
                index = self.model.index(row, 3)
                self.ui.tableView.setIndexWidget(index, but_del)