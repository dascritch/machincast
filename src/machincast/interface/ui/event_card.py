# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'event_card.ui'
##
## Created by: Qt User Interface Compiler version 6.10.3
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox,
    QDateTimeEdit, QFormLayout, QGridLayout, QGroupBox,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QPushButton, QSizePolicy, QSpacerItem, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget)

class Ui_EventCard(object):
    def setupUi(self, EventCard):
        if not EventCard.objectName():
            EventCard.setObjectName(u"EventCard")
        EventCard.resize(1100, 700)
        self.arrangement = QVBoxLayout(EventCard)
        self.arrangement.setObjectName(u"arrangement")
        self.top = QHBoxLayout()
        self.top.setObjectName(u"top")
        self.form = QFormLayout()
        self.form.setObjectName(u"form")
        self.internal_name_caption = QLabel(EventCard)
        self.internal_name_caption.setObjectName(u"internal_name_caption")

        self.form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.internal_name_caption)

        self.internal_name = QLineEdit(EventCard)
        self.internal_name.setObjectName(u"internal_name")
        self.internal_name.setMaxLength(255)

        self.form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.internal_name)

        self.public_name_caption = QLabel(EventCard)
        self.public_name_caption.setObjectName(u"public_name_caption")

        self.form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.public_name_caption)

        self.public_name = QLineEdit(EventCard)
        self.public_name.setObjectName(u"public_name")
        self.public_name.setMaxLength(255)

        self.form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.public_name)

        self.priority_caption = QLabel(EventCard)
        self.priority_caption.setObjectName(u"priority_caption")

        self.form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.priority_caption)

        self.priority = QComboBox(EventCard)
        self.priority.setObjectName(u"priority")

        self.form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.priority)

        self.hiding_caption = QLabel(EventCard)
        self.hiding_caption.setObjectName(u"hiding_caption")

        self.form.setWidget(3, QFormLayout.ItemRole.LabelRole, self.hiding_caption)

        self.hiding = QComboBox(EventCard)
        self.hiding.setObjectName(u"hiding")

        self.form.setWidget(3, QFormLayout.ItemRole.FieldRole, self.hiding)

        self.end_of_list_caption = QLabel(EventCard)
        self.end_of_list_caption.setObjectName(u"end_of_list_caption")

        self.form.setWidget(4, QFormLayout.ItemRole.LabelRole, self.end_of_list_caption)

        self.end_of_list_layout = QHBoxLayout()
        self.end_of_list_layout.setObjectName(u"end_of_list_layout")
        self.end_of_list = QComboBox(EventCard)
        self.end_of_list.setObjectName(u"end_of_list")

        self.end_of_list_layout.addWidget(self.end_of_list)

        self.end_fallback = QComboBox(EventCard)
        self.end_fallback.setObjectName(u"end_fallback")

        self.end_of_list_layout.addWidget(self.end_fallback)


        self.form.setLayout(4, QFormLayout.ItemRole.FieldRole, self.end_of_list_layout)

        self.stream_fallback_caption = QLabel(EventCard)
        self.stream_fallback_caption.setObjectName(u"stream_fallback_caption")

        self.form.setWidget(5, QFormLayout.ItemRole.LabelRole, self.stream_fallback_caption)

        self.stream_fallback = QComboBox(EventCard)
        self.stream_fallback.setObjectName(u"stream_fallback")

        self.form.setWidget(5, QFormLayout.ItemRole.FieldRole, self.stream_fallback)


        self.top.addLayout(self.form)

        self.grid_group = QGroupBox(EventCard)
        self.grid_group.setObjectName(u"grid_group")
        self.grid_layout = QGridLayout(self.grid_group)
        self.grid_layout.setObjectName(u"grid_layout")
        self.has_start = QCheckBox(self.grid_group)
        self.has_start.setObjectName(u"has_start")

        self.grid_layout.addWidget(self.has_start, 0, 0, 1, 1)

        self.start = QDateTimeEdit(self.grid_group)
        self.start.setObjectName(u"start")
        self.start.setEnabled(False)
        self.start.setDisplayFormat(u"dd/MM/yyyy HH:mm")
        self.start.setCalendarPopup(True)

        self.grid_layout.addWidget(self.start, 0, 1, 1, 1)

        self.has_end = QCheckBox(self.grid_group)
        self.has_end.setObjectName(u"has_end")

        self.grid_layout.addWidget(self.has_end, 1, 0, 1, 1)

        self.end = QDateTimeEdit(self.grid_group)
        self.end.setObjectName(u"end")
        self.end.setEnabled(False)
        self.end.setDisplayFormat(u"dd/MM/yyyy HH:mm")
        self.end.setCalendarPopup(True)

        self.grid_layout.addWidget(self.end, 1, 1, 1, 1)

        self.day_layout = QHBoxLayout()
        self.day_layout.setObjectName(u"day_layout")
        self.monday = QCheckBox(self.grid_group)
        self.monday.setObjectName(u"monday")

        self.day_layout.addWidget(self.monday)

        self.tuesday = QCheckBox(self.grid_group)
        self.tuesday.setObjectName(u"tuesday")

        self.day_layout.addWidget(self.tuesday)

        self.wednesday = QCheckBox(self.grid_group)
        self.wednesday.setObjectName(u"wednesday")

        self.day_layout.addWidget(self.wednesday)

        self.thursday = QCheckBox(self.grid_group)
        self.thursday.setObjectName(u"thursday")

        self.day_layout.addWidget(self.thursday)

        self.friday = QCheckBox(self.grid_group)
        self.friday.setObjectName(u"friday")

        self.day_layout.addWidget(self.friday)

        self.saturday = QCheckBox(self.grid_group)
        self.saturday.setObjectName(u"saturday")

        self.day_layout.addWidget(self.saturday)

        self.sunday = QCheckBox(self.grid_group)
        self.sunday.setObjectName(u"sunday")

        self.day_layout.addWidget(self.sunday)


        self.grid_layout.addLayout(self.day_layout, 2, 0, 1, 2)

        self.grid_explanation = QLabel(self.grid_group)
        self.grid_explanation.setObjectName(u"grid_explanation")
        self.grid_explanation.setWordWrap(True)

        self.grid_layout.addWidget(self.grid_explanation, 3, 0, 1, 2)


        self.top.addWidget(self.grid_group)


        self.arrangement.addLayout(self.top)

        self.lists = QHBoxLayout()
        self.lists.setObjectName(u"lists")
        self.item_group = QGroupBox(EventCard)
        self.item_group.setObjectName(u"item_group")
        self.item_layout = QVBoxLayout(self.item_group)
        self.item_layout.setObjectName(u"item_layout")
        self.items = QTreeWidget(self.item_group)
        self.items.setObjectName(u"items")
        self.items.setAlternatingRowColors(True)
        self.items.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.items.setRootIsDecorated(False)
        self.items.setUniformRowHeights(True)

        self.item_layout.addWidget(self.items)

        self.warning = QLabel(self.item_group)
        self.warning.setObjectName(u"warning")
        self.warning.setWordWrap(True)

        self.item_layout.addWidget(self.warning)

        self.item_buttons = QHBoxLayout()
        self.item_buttons.setObjectName(u"item_buttons")
        self.add_sounds = QPushButton(self.item_group)
        self.add_sounds.setObjectName(u"add_sounds")

        self.item_buttons.addWidget(self.add_sounds)

        self.add_banks = QPushButton(self.item_group)
        self.add_banks.setObjectName(u"add_banks")

        self.item_buttons.addWidget(self.add_banks)

        self.add_sequences = QPushButton(self.item_group)
        self.add_sequences.setObjectName(u"add_sequences")

        self.item_buttons.addWidget(self.add_sequences)

        self.add_feeds = QPushButton(self.item_group)
        self.add_feeds.setObjectName(u"add_feeds")

        self.item_buttons.addWidget(self.add_feeds)

        self.add_space = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.item_buttons.addItem(self.add_space)


        self.item_layout.addLayout(self.item_buttons)

        self.order_buttons = QHBoxLayout()
        self.order_buttons.setObjectName(u"order_buttons")
        self.remove_item = QPushButton(self.item_group)
        self.remove_item.setObjectName(u"remove_item")

        self.order_buttons.addWidget(self.remove_item)

        self.item_space = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.order_buttons.addItem(self.item_space)

        self.raise_ = QPushButton(self.item_group)
        self.raise_.setObjectName(u"raise_")

        self.order_buttons.addWidget(self.raise_)

        self.go_down = QPushButton(self.item_group)
        self.go_down.setObjectName(u"go_down")

        self.order_buttons.addWidget(self.go_down)


        self.item_layout.addLayout(self.order_buttons)


        self.lists.addWidget(self.item_group)


        self.arrangement.addLayout(self.lists)

        self.foot = QHBoxLayout()
        self.foot.setObjectName(u"foot")
        self.delete = QPushButton(EventCard)
        self.delete.setObjectName(u"delete")

        self.foot.addWidget(self.delete)

        self.duplicate = QPushButton(EventCard)
        self.duplicate.setObjectName(u"duplicate")

        self.foot.addWidget(self.duplicate)

        self.message = QLabel(EventCard)
        self.message.setObjectName(u"message")
        self.message.setWordWrap(True)

        self.foot.addWidget(self.message)

        self.cancel = QPushButton(EventCard)
        self.cancel.setObjectName(u"cancel")

        self.foot.addWidget(self.cancel)

        self.save = QPushButton(EventCard)
        self.save.setObjectName(u"save")

        self.foot.addWidget(self.save)

        self.foot.setStretch(2, 1)

        self.arrangement.addLayout(self.foot)

        self.arrangement.setStretch(1, 1)
#if QT_CONFIG(shortcut)
        self.internal_name_caption.setBuddy(self.internal_name)
        self.public_name_caption.setBuddy(self.public_name)
        self.priority_caption.setBuddy(self.priority)
        self.hiding_caption.setBuddy(self.hiding)
        self.end_of_list_caption.setBuddy(self.end_of_list)
        self.stream_fallback_caption.setBuddy(self.stream_fallback)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(EventCard)

        self.save.setDefault(True)


        QMetaObject.connectSlotsByName(EventCard)
    # setupUi

    def retranslateUi(self, EventCard):
        self.internal_name_caption.setText(QCoreApplication.translate("EventCard", u"&Internal name", None))
        self.internal_name.setPlaceholderText(QCoreApplication.translate("EventCard", u"Required, and unique to this event", None))
        self.public_name_caption.setText(QCoreApplication.translate("EventCard", u"P&ublic name", None))
        self.public_name.setPlaceholderText(QCoreApplication.translate("EventCard", u"Shown instead of the hidden artist and title; optional", None))
        self.priority_caption.setText(QCoreApplication.translate("EventCard", u"P&riority", None))
        self.hiding_caption.setText(QCoreApplication.translate("EventCard", u"&Artist and title", None))
        self.end_of_list_caption.setText(QCoreApplication.translate("EventCard", u"End of the &list", None))
        self.stream_fallback_caption.setText(QCoreApplication.translate("EventCard", u"Fallback of a &dropped stream", None))
        self.grid_group.setTitle(QCoreApplication.translate("EventCard", u"Grid: first occurrence, and days when it comes back", None))
        self.has_start.setText(QCoreApplication.translate("EventCard", u"&Start", None))
        self.has_end.setText(QCoreApplication.translate("EventCard", u"&End", None))
        self.monday.setText(QCoreApplication.translate("EventCard", u"Monday", None))
        self.tuesday.setText(QCoreApplication.translate("EventCard", u"Tuesday", None))
        self.wednesday.setText(QCoreApplication.translate("EventCard", u"Wednesday", None))
        self.thursday.setText(QCoreApplication.translate("EventCard", u"Thursday", None))
        self.friday.setText(QCoreApplication.translate("EventCard", u"Friday", None))
        self.saturday.setText(QCoreApplication.translate("EventCard", u"Saturday", None))
        self.sunday.setText(QCoreApplication.translate("EventCard", u"Sunday", None))
        self.grid_explanation.setText(QCoreApplication.translate("EventCard", u"With no day ticked, the event has only one occurrence. Without an end, a show or a special lasts until the end of its list; a background programming without a start is permanent, and serves as background.", None))
        self.item_group.setTitle(QCoreApplication.translate("EventCard", u"Play list, in the order of playing", None))
        ___qtreewidgetitem = self.items.headerItem()
        ___qtreewidgetitem.setText(2, QCoreApplication.translate("EventCard", u"Detail", None))
        ___qtreewidgetitem.setText(1, QCoreApplication.translate("EventCard", u"Element", None))
        ___qtreewidgetitem.setText(0, QCoreApplication.translate("EventCard", u"Kind", u"category"))
        self.add_sounds.setText(QCoreApplication.translate("EventCard", u"\u2795 Add sounds\u2026", None))
        self.add_banks.setText(QCoreApplication.translate("EventCard", u"\u2795 Add banks\u2026", None))
        self.add_sequences.setText(QCoreApplication.translate("EventCard", u"\u2795 Add sequences\u2026", None))
#if QT_CONFIG(tooltip)
        self.add_feeds.setToolTip(QCoreApplication.translate("EventCard", u"Adds the stream that follows each chosen feed, or creates one when saving", None))
#endif // QT_CONFIG(tooltip)
        self.add_feeds.setText(QCoreApplication.translate("EventCard", u"\u2795 Add feeds\u2026", None))
        self.remove_item.setText(QCoreApplication.translate("EventCard", u"\u2796 Remove the element", None))
        self.raise_.setText(QCoreApplication.translate("EventCard", u"\u21a5 Move up", None))
        self.go_down.setText(QCoreApplication.translate("EventCard", u"\u21a7 Move down", None))
        self.delete.setText(QCoreApplication.translate("EventCard", u"\u274c Delete\u2026", None))
#if QT_CONFIG(tooltip)
        self.delete.setToolTip(QCoreApplication.translate("EventCard", u"Deletes the element from the database, after confirmation; no file is touched.", None))
#endif // QT_CONFIG(tooltip)
        self.duplicate.setText(QCoreApplication.translate("EventCard", u"Duplicate", None))
#if QT_CONFIG(tooltip)
        self.duplicate.setToolTip(QCoreApplication.translate("EventCard", u"Opens a copy of the element in a new card; nothing is saved before \u201cSave\u201d.", None))
#endif // QT_CONFIG(tooltip)
        self.cancel.setText(QCoreApplication.translate("EventCard", u"Cancel the changes", None))
        self.save.setText(QCoreApplication.translate("EventCard", u"Save", None))
        pass
    # retranslateUi

