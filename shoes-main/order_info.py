from PySide6.QtWidgets import QWidget,QMessageBox,QHeaderView,QTableView,QComboBox,QSpinBox,QPushButton
from PySide6.QtUiTools import QUiLoader
from PySide6.QtGui import QPixmap,QIcon,QStandardItemModel, QStandardItem
from sqlalchemy.orm import Session
from PySide6.QtCore import Qt, Signal
from models import create, engine,Tovars,Size,TovarItems,Orders,OrdersItems,User
from info import Info


class OrderInfo(QWidget):
    def __init__(self,main_window,zakaz_window=None, parent=None):
        super().__init__(parent)
        #загружаем UI
        loader = QUiLoader()
        self.ui = loader.load("order_info.ui", self)
        #заголовок окна
        self.setWindowTitle('Заказ')
        #логотип фирмы загружаем
        self.setWindowIcon(QIcon('Чудо Обувь.ico'))
        self.main=main_window
        self.order = None
        self.zakaz = zakaz_window
        self.load_users()


        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(["ID","Товар","Размер","Количество","Цена",""])
        self.ui.tableView.setModel(self.model)

        self.ui.tableView.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.ui.tableView.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.ui.pushButton.clicked.connect(self.close)
        self.ui.pushButton_2.clicked.connect(self.add_tovar)
        self.ui.pushButton_3.clicked.connect(self.save_order)

    #сохранить изменение в заказе
    def save_order(self,tovar):
        user = self.ui.comboBox.currentData()
        date = self.ui.dateEdit.date().toPython()
        with Session(engine) as db:
            db_order = db.query(Orders).get(self.order.id)
            if db_order and user:
                db_order.user_id = user.id
                db_order.date = date
                db.commit()

        for row in range(self.model.rowCount()):
            id_item = self.model.item(row,0)

            size_index=self.model.index(row,2)
            #перебираем таблицу с товарами
            combo = self.ui.tableView.indexWidget(size_index)
            size=combo.currentData()
            count_index = self.model.index(row,3)
            spin=self.ui.tableView.indexWidget(count_index)
            count=spin.value()


            if id_item is not None and id_item.text():
                id = int(id_item.text())

                #обновим объект
                with Session(engine) as db:
                    order_item=db.query(OrdersItems).get(id)
                    order_item.size_id = size.id
                    order_item.amount = count
                    db.add(order_item)
                    db.commit()
            else:
                tovar=self.model.item(row,1).data(256)

                # order_id=self.model.item(row,0).data(256)
                with Session(engine) as db:
                    new_order_item=OrdersItems(order_id=self.order.id,tovar_id=tovar.id,size_id=size.id,amount=count,price=tovar.price)
                    db.add(new_order_item)
                    db.commit()
                with Session(engine) as db:
                    item=db.query(TovarItems).filter_by(tovar_id=tovar.id).first()
                    item.amount -= count
                    db.commit()
                    self.main.load_tovars()

            print('объект обновлен')
            if self.zakaz:
                self.zakaz.load_orders()

        self.close()

    #удаление товара
    def delete_item(self,tovar):
        but_del = self.sender()
        reply = QMessageBox.question(
            self, "Подтверждение", "Удалить товар из заказа?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        #count_index = self.model.index(row,3)
        #spin=self.ui.tableView.indexWidget(count_index)
        #count=spin.value()
        if but_del.item_id:
            with Session(engine) as db:
                item = db.query(OrdersItems).get(but_del.item_id)
                db.delete(item)
                db.commit()

            with Session(engine) as db:
                item = db.query(TovarItems).filter_by(tovar_id=tovar.id).first()
                #item.amount += count
                db.add(item)
                db.commit()

    #само добавления товара
    def add(self, tovar):
        #создаем ячейки таблицы
        id=QStandardItem()
        product= QStandardItem(tovar.name)
        product.setData(tovar,256)
        price=QStandardItem(f"{float(tovar.price)}")
        self.model.appendRow([id,product,QStandardItem(), QStandardItem(),price,QStandardItem()])

        combo=QComboBox(self)
        #получим все размеры для этого товара (со склада)
        with Session(engine) as db:
            sizes=db.query(TovarItems).filter_by(tovar_id=tovar.id).all()
            for s in sizes:
                combo.addItem(s.size.name, s.size)

        #кол-во
        spinbox= QSpinBox(self)
        spinbox.setValue(1)

        #кнопка удаление
        but_del = QPushButton("Удалить")
        but_del.item_id =  None
        but_del.clicked.connect(self.delete_item)

        #вставляем виджет в ячейку
        row = self.model.rowCount() - 1
        index= self.model.index(row,2)
        index2=self.model.index(row,3)
        index3=self.model.index(row,5)
        self.ui.tableView.setIndexWidget(index, combo)
        self.ui.tableView.setIndexWidget(index2, spinbox)
        self.ui.tableView.setIndexWidget(index3, but_del)

        #покажем окно "модально"
        self.setWindowFlag(Qt.Window)
        self.setWindowModality(Qt.ApplicationModal)
        self.show()

    #добавить товар в заказ
    def add_tovar(self):
        self.hide()
        #переключим метку на главной странице
        self.main.is_main= False
        self.main.showNormal()
        self.main.activateWindow()

    #загрузка списка пользователя
    def load_users(self):
        self.ui.comboBox.clear()
        with Session(engine) as db:
            users = db.query(User).all()
            for u in users:
                self.ui.comboBox.addItem(str(u),u)

    def show_window(self, order):
        self.order = order
        #выводим данные заказа
        self.ui.label.setText(f'Заказ № {order.id}')
        self.ui.dateEdit.setDate(order.date)
        #выбрать пользователя
        for i in range(self.ui.comboBox.count()):
            item_user=self.ui.comboBox.itemData(i)
            if item_user and item_user.id == order.user.id:
                self.ui.comboBox.setCurrentIndex(i)
                break
        #список товаров в заказе
        self.model.clear()
        self.model.setHorizontalHeaderLabels(["ID","Товар","Размер","Количество","Цена",""])
        with Session(engine) as db:
            order_items = db.query(OrdersItems).filter_by(order_id=order.id).all()
            for i in order_items:
                #создаем ячейки таблицы
                id=QStandardItem(str(i.id))
                #сохраняем сам объект заказа в первую ячейку (удобно при клике)
                id.setData(i,256)
                tovar= QStandardItem(i.tovar.name)
                #цена
                price=QStandardItem(f"{float(i.price)}")
                self.model.appendRow([id,tovar,QStandardItem(), QStandardItem(),price,QStandardItem()])

                combo=QComboBox(self)
                #получим все размеры для этого товара (со склада)
                sizes=db.query(TovarItems).filter_by(tovar_id=i.tovar_id).all()
                for s in sizes:
                    combo.addItem(s.size.name, s.size)
                    #если это нужный размер - выберем его
                    if s.size.id == i.size.id:
                        combo.setCurrentIndex(combo.count() - 1)
                #кол-во
                spinbox= QSpinBox(self)
                spinbox.setValue(i.amount)

                #кнопка удаление
                but_del = QPushButton("Удалить")
                but_del.item_id = i.id if i else None
                but_del.clicked.connect(self.delete_item)

                #вставляем виджет в ячейку
                row = self.model.rowCount() - 1
                index= self.model.index(row,2)
                index2=self.model.index(row,3)
                index3=self.model.index(row,5)
                self.ui.tableView.setIndexWidget(index, combo)
                self.ui.tableView.setIndexWidget(index2, spinbox)
                self.ui.tableView.setIndexWidget(index3, but_del)

        #покажем окно "модально"
        self.setWindowFlag(Qt.Window)
        self.setWindowModality(Qt.ApplicationModal)
        self.show()