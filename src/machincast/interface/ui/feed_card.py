# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'feed_card.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QPushButton, QSizePolicy, QSlider,
    QSpacerItem, QToolButton, QVBoxLayout, QWidget)

class Ui_FeedCard(object):
    def setupUi(self, FeedCard):
        if not FeedCard.objectName():
            FeedCard.setObjectName(u"FeedCard")
        FeedCard.resize(900, 600)
        self.arrangement = QVBoxLayout(FeedCard)
        self.arrangement.setObjectName(u"arrangement")
        self.form = QFormLayout()
        self.form.setObjectName(u"form")
        self.name_caption = QLabel(FeedCard)
        self.name_caption.setObjectName(u"name_caption")

        self.form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.name_caption)

        self.name = QLineEdit(FeedCard)
        self.name.setObjectName(u"name")
        self.name.setMaxLength(255)

        self.form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.name)

        self.url_caption = QLabel(FeedCard)
        self.url_caption.setObjectName(u"url_caption")

        self.form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.url_caption)

        self.url = QLineEdit(FeedCard)
        self.url.setObjectName(u"url")

        self.form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.url)

        self.buffer_caption = QLabel(FeedCard)
        self.buffer_caption.setObjectName(u"buffer_caption")

        self.form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.buffer_caption)

        self.buffer_layout = QHBoxLayout()
        self.buffer_layout.setObjectName(u"buffer_layout")
        self.buffer = QSlider(FeedCard)
        self.buffer.setObjectName(u"buffer")
        self.buffer.setMinimum(2)
        self.buffer.setMaximum(10)
        self.buffer.setPageStep(1)
        self.buffer.setOrientation(Qt.Orientation.Horizontal)
        self.buffer.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.buffer.setTickInterval(1)

        self.buffer_layout.addWidget(self.buffer)

        self.buffer_value = QLabel(FeedCard)
        self.buffer_value.setObjectName(u"buffer_value")

        self.buffer_layout.addWidget(self.buffer_value)

        self.buffer_layout.setStretch(0, 1)

        self.form.setLayout(2, QFormLayout.ItemRole.FieldRole, self.buffer_layout)

        self.buffer_explanation = QLabel(FeedCard)
        self.buffer_explanation.setObjectName(u"buffer_explanation")
        self.buffer_explanation.setWordWrap(True)

        self.form.setWidget(3, QFormLayout.ItemRole.FieldRole, self.buffer_explanation)


        self.arrangement.addLayout(self.form)

        self.authentication_group = QGroupBox(FeedCard)
        self.authentication_group.setObjectName(u"authentication_group")
        self.authentication_form = QFormLayout(self.authentication_group)
        self.authentication_form.setObjectName(u"authentication_form")
        self.authentication_caption = QLabel(self.authentication_group)
        self.authentication_caption.setObjectName(u"authentication_caption")

        self.authentication_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.authentication_caption)

        self.authentication = QComboBox(self.authentication_group)
        self.authentication.setObjectName(u"authentication")

        self.authentication_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.authentication)

        self.user_caption = QLabel(self.authentication_group)
        self.user_caption.setObjectName(u"user_caption")

        self.authentication_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.user_caption)

        self.user = QLineEdit(self.authentication_group)
        self.user.setObjectName(u"user")
        self.user.setMaxLength(255)

        self.authentication_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.user)

        self.header_caption = QLabel(self.authentication_group)
        self.header_caption.setObjectName(u"header_caption")

        self.authentication_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.header_caption)

        self.header = QLineEdit(self.authentication_group)
        self.header.setObjectName(u"header")
        self.header.setMaxLength(255)
        self.header.setPlaceholderText(u"Authorization")

        self.authentication_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.header)

        self.secret_caption = QLabel(self.authentication_group)
        self.secret_caption.setObjectName(u"secret_caption")

        self.authentication_form.setWidget(3, QFormLayout.ItemRole.LabelRole, self.secret_caption)

        self.secret_line = QHBoxLayout()
        self.secret_line.setObjectName(u"secret_line")
        self.secret = QLineEdit(self.authentication_group)
        self.secret.setObjectName(u"secret")
        self.secret.setEchoMode(QLineEdit.EchoMode.Password)

        self.secret_line.addWidget(self.secret)

        self.reveal = QToolButton(self.authentication_group)
        self.reveal.setObjectName(u"reveal")
        self.reveal.setCheckable(True)
        self.reveal.setText(u"\U0001f441")

        self.secret_line.addWidget(self.reveal)

        self.secret_line.setStretch(0, 1)

        self.authentication_form.setLayout(3, QFormLayout.ItemRole.FieldRole, self.secret_line)


        self.arrangement.addWidget(self.authentication_group)

        self.fallback_group = QGroupBox(FeedCard)
        self.fallback_group.setObjectName(u"fallback_group")
        self.fallback_layout = QVBoxLayout(self.fallback_group)
        self.fallback_layout.setObjectName(u"fallback_layout")
        self.fallback_line = QHBoxLayout()
        self.fallback_line.setObjectName(u"fallback_line")
        self.fallback_urls = QListWidget(self.fallback_group)
        self.fallback_urls.setObjectName(u"fallback_urls")
        self.fallback_urls.setAlternatingRowColors(True)
        self.fallback_urls.setMaximumSize(QSize(16777215, 96))

        self.fallback_line.addWidget(self.fallback_urls)

        self.fallback_buttons = QVBoxLayout()
        self.fallback_buttons.setObjectName(u"fallback_buttons")
        self.add_fallback = QToolButton(self.fallback_group)
        self.add_fallback.setObjectName(u"add_fallback")
        self.add_fallback.setText(u"+")

        self.fallback_buttons.addWidget(self.add_fallback)

        self.remove_fallback = QToolButton(self.fallback_group)
        self.remove_fallback.setObjectName(u"remove_fallback")
        self.remove_fallback.setText(u"\u2212")

        self.fallback_buttons.addWidget(self.remove_fallback)

        self.raise_fallback = QToolButton(self.fallback_group)
        self.raise_fallback.setObjectName(u"raise_fallback")
        self.raise_fallback.setText(u"\u25b2")

        self.fallback_buttons.addWidget(self.raise_fallback)

        self.lower_fallback = QToolButton(self.fallback_group)
        self.lower_fallback.setObjectName(u"lower_fallback")
        self.lower_fallback.setText(u"\u25bc")

        self.fallback_buttons.addWidget(self.lower_fallback)


        self.fallback_line.addLayout(self.fallback_buttons)

        self.fallback_line.setStretch(0, 1)

        self.fallback_layout.addLayout(self.fallback_line)


        self.arrangement.addWidget(self.fallback_group)

        self.listening = QHBoxLayout()
        self.listening.setObjectName(u"listening")
        self.preview = QPushButton(FeedCard)
        self.preview.setObjectName(u"preview")

        self.listening.addWidget(self.preview)

        self.listening_space = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.listening.addItem(self.listening_space)

        self.listening.setStretch(1, 1)

        self.arrangement.addLayout(self.listening)

        self.stream_group = QGroupBox(FeedCard)
        self.stream_group.setObjectName(u"stream_group")
        self.stream_layout = QVBoxLayout(self.stream_group)
        self.stream_layout.setObjectName(u"stream_layout")
        self.streams = QListWidget(self.stream_group)
        self.streams.setObjectName(u"streams")
        self.streams.setAlternatingRowColors(True)

        self.stream_layout.addWidget(self.streams)

        self.stream_explanation = QLabel(self.stream_group)
        self.stream_explanation.setObjectName(u"stream_explanation")
        self.stream_explanation.setWordWrap(True)

        self.stream_layout.addWidget(self.stream_explanation)


        self.arrangement.addWidget(self.stream_group)

        self.foot = QHBoxLayout()
        self.foot.setObjectName(u"foot")
        self.delete = QPushButton(FeedCard)
        self.delete.setObjectName(u"delete")

        self.foot.addWidget(self.delete)

        self.message = QLabel(FeedCard)
        self.message.setObjectName(u"message")
        self.message.setWordWrap(True)

        self.foot.addWidget(self.message)

        self.cancel = QPushButton(FeedCard)
        self.cancel.setObjectName(u"cancel")

        self.foot.addWidget(self.cancel)

        self.save = QPushButton(FeedCard)
        self.save.setObjectName(u"save")

        self.foot.addWidget(self.save)

        self.foot.setStretch(1, 1)

        self.arrangement.addLayout(self.foot)

        self.arrangement.setStretch(4, 1)
#if QT_CONFIG(shortcut)
        self.name_caption.setBuddy(self.name)
        self.url_caption.setBuddy(self.url)
        self.buffer_caption.setBuddy(self.buffer)
        self.authentication_caption.setBuddy(self.authentication)
        self.user_caption.setBuddy(self.user)
        self.header_caption.setBuddy(self.header)
        self.secret_caption.setBuddy(self.secret)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(FeedCard)

        self.save.setDefault(True)


        QMetaObject.connectSlotsByName(FeedCard)
    # setupUi

    def retranslateUi(self, FeedCard):
        self.name_caption.setText(QCoreApplication.translate("FeedCard", u"&Name", None))
        self.name.setPlaceholderText(QCoreApplication.translate("FeedCard", u"Required, and unique to this feed", None))
        self.url_caption.setText(QCoreApplication.translate("FeedCard", u"A&ddress", None))
        self.url.setPlaceholderText(QCoreApplication.translate("FeedCard", u"https://\u2026: the address of the stream, required", None))
        self.buffer_caption.setText(QCoreApplication.translate("FeedCard", u"&Buffer", None))
        self.buffer_explanation.setText(QCoreApplication.translate("FeedCard", u"The stream waits for its buffer to be full before playing. Short, it starts quickly, but may not be enough for an irregular network; long, it holds better, but takes longer to start and to restart.", None))
        self.authentication_group.setTitle(QCoreApplication.translate("FeedCard", u"Authentication", None))
        self.authentication_caption.setText(QCoreApplication.translate("FeedCard", u"&Kind", None))
        self.user_caption.setText(QCoreApplication.translate("FeedCard", u"Acco&unt", None))
        self.header_caption.setText(QCoreApplication.translate("FeedCard", u"&Header", None))
#if QT_CONFIG(tooltip)
        self.header.setToolTip(QCoreApplication.translate("FeedCard", u"The name of the HTTP header sent with each request, most often Authorization", None))
#endif // QT_CONFIG(tooltip)
        self.secret_caption.setText(QCoreApplication.translate("FeedCard", u"&Password", None))
#if QT_CONFIG(tooltip)
        self.reveal.setToolTip(QCoreApplication.translate("FeedCard", u"Reveal the secret", None))
#endif // QT_CONFIG(tooltip)
        self.fallback_group.setTitle(QCoreApplication.translate("FeedCard", u"Fallback addresses", None))
#if QT_CONFIG(tooltip)
        self.fallback_urls.setToolTip(QCoreApplication.translate("FeedCard", u"Addresses tried in this order when the address of the feed gives no sound; double-click one to change it", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.add_fallback.setToolTip(QCoreApplication.translate("FeedCard", u"Add a fallback address", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.remove_fallback.setToolTip(QCoreApplication.translate("FeedCard", u"Remove the selected fallback address", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.raise_fallback.setToolTip(QCoreApplication.translate("FeedCard", u"Try the selected fallback address earlier", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.lower_fallback.setToolTip(QCoreApplication.translate("FeedCard", u"Try the selected fallback address later", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.preview.setToolTip(QCoreApplication.translate("FeedCard", u"Listen to the stream of the feed as set here, even unsaved, on the pre-listen output, never on air", None))
#endif // QT_CONFIG(tooltip)
        self.preview.setText(QCoreApplication.translate("FeedCard", u"Pre-listen\u2026", None))
        self.stream_group.setTitle(QCoreApplication.translate("FeedCard", u"Streams that follow it", None))
        self.stream_explanation.setText(QCoreApplication.translate("FeedCard", u"These streams play the address of the feed: a new address applies to all. A stream chooses its feed in its card.", None))
        self.delete.setText(QCoreApplication.translate("FeedCard", u"\u274c Delete\u2026", None))
#if QT_CONFIG(tooltip)
        self.delete.setToolTip(QCoreApplication.translate("FeedCard", u"Deletes the element from the database, after confirmation; no file is touched.", None))
#endif // QT_CONFIG(tooltip)
        self.cancel.setText(QCoreApplication.translate("FeedCard", u"Cancel the changes", None))
        self.save.setText(QCoreApplication.translate("FeedCard", u"Save", None))
        pass
    # retranslateUi

