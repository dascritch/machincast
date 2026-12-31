# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'preferences.ui'
##
## Created by: Qt User Interface Compiler version 6.10.2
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
from PySide6.QtWidgets import (QAbstractButton, QApplication, QCheckBox, QComboBox,
    QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QSizePolicy, QSlider, QSpacerItem,
    QSpinBox, QTimeEdit, QVBoxLayout, QWidget)

from machincast.interface.tab_widget import TabWidget

class Ui_PreferencesWindow(object):
    def setupUi(self, PreferencesWindow):
        if not PreferencesWindow.objectName():
            PreferencesWindow.setObjectName(u"PreferencesWindow")
        self.arrangement = QVBoxLayout(PreferencesWindow)
        self.arrangement.setObjectName(u"arrangement")
        self.pages = TabWidget(PreferencesWindow)
        self.pages.setObjectName(u"pages")
        self.page_crossfades = QWidget()
        self.page_crossfades.setObjectName(u"page_crossfades")
        self.crossfades_layout = QVBoxLayout(self.page_crossfades)
        self.crossfades_layout.setObjectName(u"crossfades_layout")
        self.silence_group = QGroupBox(self.page_crossfades)
        self.silence_group.setObjectName(u"silence_group")
        self.silence_form = QFormLayout(self.silence_group)
        self.silence_form.setObjectName(u"silence_form")
        self.silence_threshold_caption = QLabel(self.silence_group)
        self.silence_threshold_caption.setObjectName(u"silence_threshold_caption")

        self.silence_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.silence_threshold_caption)

        self.silence_threshold = QDoubleSpinBox(self.silence_group)
        self.silence_threshold.setObjectName(u"silence_threshold")
        self.silence_threshold.setSuffix(u" dB")
        self.silence_threshold.setDecimals(1)
        self.silence_threshold.setMinimum(-100.000000000000000)
        self.silence_threshold.setMaximum(-0.100000000000000)
        self.silence_threshold.setSingleStep(1.000000000000000)
        self.silence_threshold.setValue(-40.000000000000000)

        self.silence_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.silence_threshold)

        self.silence_explanation = QLabel(self.silence_group)
        self.silence_explanation.setObjectName(u"silence_explanation")
        self.silence_explanation.setWordWrap(True)

        self.silence_form.setWidget(1, QFormLayout.ItemRole.SpanningRole, self.silence_explanation)


        self.crossfades_layout.addWidget(self.silence_group)

        self.crossfades_group = QGroupBox(self.page_crossfades)
        self.crossfades_group.setObjectName(u"crossfades_group")
        self.crossfades_form = QFormLayout(self.crossfades_group)
        self.crossfades_form.setObjectName(u"crossfades_form")
        self.maximum_caption = QLabel(self.crossfades_group)
        self.maximum_caption.setObjectName(u"maximum_caption")

        self.crossfades_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.maximum_caption)

        self.maximum = QDoubleSpinBox(self.crossfades_group)
        self.maximum.setObjectName(u"maximum")
        self.maximum.setSuffix(u" s")
        self.maximum.setMaximum(10.000000000000000)

        self.crossfades_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.maximum)

        self.has_start = QCheckBox(self.crossfades_group)
        self.has_start.setObjectName(u"has_start")

        self.crossfades_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.has_start)

        self.start = QDoubleSpinBox(self.crossfades_group)
        self.start.setObjectName(u"start")
        self.start.setEnabled(False)
        self.start.setSuffix(u" s")

        self.crossfades_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.start)

        self.has_end = QCheckBox(self.crossfades_group)
        self.has_end.setObjectName(u"has_end")

        self.crossfades_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.has_end)

        self.end = QDoubleSpinBox(self.crossfades_group)
        self.end.setObjectName(u"end")
        self.end.setEnabled(False)
        self.end.setSuffix(u" s")

        self.crossfades_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.end)


        self.crossfades_layout.addWidget(self.crossfades_group)

        self.position_group = QGroupBox(self.page_crossfades)
        self.position_group.setObjectName(u"position_group")
        self.position_form = QFormLayout(self.position_group)
        self.position_form.setObjectName(u"position_form")
        self.entry_position_caption = QLabel(self.position_group)
        self.entry_position_caption.setObjectName(u"entry_position_caption")

        self.position_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.entry_position_caption)

        self.entry_position = QComboBox(self.position_group)
        self.entry_position.setObjectName(u"entry_position")

        self.position_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.entry_position)

        self.output_position_caption = QLabel(self.position_group)
        self.output_position_caption.setObjectName(u"output_position_caption")

        self.position_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.output_position_caption)

        self.output_position = QComboBox(self.position_group)
        self.output_position.setObjectName(u"output_position")

        self.position_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.output_position)

        self.recede_caption = QLabel(self.position_group)
        self.recede_caption.setObjectName(u"recede_caption")

        self.position_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.recede_caption)

        self.recede = QComboBox(self.position_group)
        self.recede.setObjectName(u"recede")

        self.position_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.recede)

        self.place_demonstration = QWidget(self.position_group)
        self.place_demonstration.setObjectName(u"place_demonstration")
        self.place_demonstration.setMinimumSize(QSize(360, 72))

        self.position_form.setWidget(3, QFormLayout.ItemRole.SpanningRole, self.place_demonstration)

        self.demonstration_legend = QLabel(self.position_group)
        self.demonstration_legend.setObjectName(u"demonstration_legend")
        self.demonstration_legend.setWordWrap(True)

        self.position_form.setWidget(4, QFormLayout.ItemRole.SpanningRole, self.demonstration_legend)


        self.crossfades_layout.addWidget(self.position_group)

        self.peak_group = QGroupBox(self.page_crossfades)
        self.peak_group.setObjectName(u"peak_group")
        self.peak_form = QFormLayout(self.peak_group)
        self.peak_form.setObjectName(u"peak_form")
        self.peak_limit_caption = QLabel(self.peak_group)
        self.peak_limit_caption.setObjectName(u"peak_limit_caption")

        self.peak_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.peak_limit_caption)

        self.peak_limit = QDoubleSpinBox(self.peak_group)
        self.peak_limit.setObjectName(u"peak_limit")
        self.peak_limit.setSuffix(u" dB")
        self.peak_limit.setDecimals(1)
        self.peak_limit.setMinimum(-100.000000000000000)
        self.peak_limit.setMaximum(0.000000000000000)
        self.peak_limit.setSingleStep(1.000000000000000)
        self.peak_limit.setValue(-10.000000000000000)

        self.peak_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.peak_limit)


        self.crossfades_layout.addWidget(self.peak_group)

        self.explanation = QLabel(self.page_crossfades)
        self.explanation.setObjectName(u"explanation")
        self.explanation.setWordWrap(True)

        self.crossfades_layout.addWidget(self.explanation)

        self.pages.addTab(self.page_crossfades, "")
        self.page_audio = QWidget()
        self.page_audio.setObjectName(u"page_audio")
        self.audio_layout = QVBoxLayout(self.page_audio)
        self.audio_layout.setObjectName(u"audio_layout")
        self.clipping_group = QGroupBox(self.page_audio)
        self.clipping_group.setObjectName(u"clipping_group")
        self.clipping_layout = QVBoxLayout(self.clipping_group)
        self.clipping_layout.setObjectName(u"clipping_layout")
        self.clipping = QCheckBox(self.clipping_group)
        self.clipping.setObjectName(u"clipping")

        self.clipping_layout.addWidget(self.clipping)


        self.audio_layout.addWidget(self.clipping_group)

        self.device_group = QGroupBox(self.page_audio)
        self.device_group.setObjectName(u"device_group")
        self.device_layout = QVBoxLayout(self.device_group)
        self.device_layout.setObjectName(u"device_layout")

        self.audio_layout.addWidget(self.device_group)

        self.audio_explanation = QLabel(self.page_audio)
        self.audio_explanation.setObjectName(u"audio_explanation")
        self.audio_explanation.setWordWrap(True)

        self.audio_layout.addWidget(self.audio_explanation)

        self.dead_air_group = QGroupBox(self.page_audio)
        self.dead_air_group.setObjectName(u"dead_air_group")
        self.dead_air_form = QFormLayout(self.dead_air_group)
        self.dead_air_form.setObjectName(u"dead_air_form")
        self.dead_air_fallback = QCheckBox(self.dead_air_group)
        self.dead_air_fallback.setObjectName(u"dead_air_fallback")

        self.dead_air_form.setWidget(0, QFormLayout.ItemRole.SpanningRole, self.dead_air_fallback)

        self.dead_air_duration_caption = QLabel(self.dead_air_group)
        self.dead_air_duration_caption.setObjectName(u"dead_air_duration_caption")

        self.dead_air_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.dead_air_duration_caption)

        self.dead_air_duration = QDoubleSpinBox(self.dead_air_group)
        self.dead_air_duration.setObjectName(u"dead_air_duration")
        self.dead_air_duration.setSuffix(u" s")
        self.dead_air_duration.setDecimals(1)
        self.dead_air_duration.setMinimum(1.000000000000000)
        self.dead_air_duration.setMaximum(300.000000000000000)
        self.dead_air_duration.setSingleStep(1.000000000000000)
        self.dead_air_duration.setValue(10.000000000000000)

        self.dead_air_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.dead_air_duration)

        self.dead_air_threshold_caption = QLabel(self.dead_air_group)
        self.dead_air_threshold_caption.setObjectName(u"dead_air_threshold_caption")

        self.dead_air_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.dead_air_threshold_caption)

        self.dead_air_threshold = QDoubleSpinBox(self.dead_air_group)
        self.dead_air_threshold.setObjectName(u"dead_air_threshold")
        self.dead_air_threshold.setSuffix(u" dB")
        self.dead_air_threshold.setDecimals(1)
        self.dead_air_threshold.setMinimum(-100.000000000000000)
        self.dead_air_threshold.setMaximum(-0.100000000000000)
        self.dead_air_threshold.setSingleStep(1.000000000000000)
        self.dead_air_threshold.setValue(-90.000000000000000)

        self.dead_air_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.dead_air_threshold)

        self.dead_air_explanation = QLabel(self.dead_air_group)
        self.dead_air_explanation.setObjectName(u"dead_air_explanation")
        self.dead_air_explanation.setWordWrap(True)

        self.dead_air_form.setWidget(3, QFormLayout.ItemRole.SpanningRole, self.dead_air_explanation)


        self.audio_layout.addWidget(self.dead_air_group)

        self.audio_space = QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.audio_layout.addItem(self.audio_space)

        self.pages.addTab(self.page_audio, "")
        self.tasks_page = QWidget()
        self.tasks_page.setObjectName(u"tasks_page")
        self.tasks_layout = QVBoxLayout(self.tasks_page)
        self.tasks_layout.setObjectName(u"tasks_layout")
        self.daily_group = QGroupBox(self.tasks_page)
        self.daily_group.setObjectName(u"daily_group")
        self.daily_layout = QVBoxLayout(self.daily_group)
        self.daily_layout.setObjectName(u"daily_layout")
        self.daily_form = QFormLayout()
        self.daily_form.setObjectName(u"daily_form")
        self.daily_caption = QLabel(self.daily_group)
        self.daily_caption.setObjectName(u"daily_caption")

        self.daily_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.daily_caption)

        self.daily = QTimeEdit(self.daily_group)
        self.daily.setObjectName(u"daily")
        self.daily.setDisplayFormat(u"HH:mm")

        self.daily_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.daily)


        self.daily_layout.addLayout(self.daily_form)

        self.daily_explanation = QLabel(self.daily_group)
        self.daily_explanation.setObjectName(u"daily_explanation")
        self.daily_explanation.setWordWrap(True)

        self.daily_layout.addWidget(self.daily_explanation)

        self.timers_missing = QLabel(self.daily_group)
        self.timers_missing.setObjectName(u"timers_missing")
        self.timers_missing.setWordWrap(True)

        self.daily_layout.addWidget(self.timers_missing)


        self.tasks_layout.addWidget(self.daily_group)

        self.database_group = QGroupBox(self.tasks_page)
        self.database_group.setObjectName(u"database_group")
        self.database_layout = QVBoxLayout(self.database_group)
        self.database_layout.setObjectName(u"database_layout")
        self.database_form = QFormLayout()
        self.database_form.setObjectName(u"database_form")
        self.retention_caption = QLabel(self.database_group)
        self.retention_caption.setObjectName(u"retention_caption")

        self.database_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.retention_caption)

        self.retention = QSpinBox(self.database_group)
        self.retention.setObjectName(u"retention")
        self.retention.setMinimum(1)
        self.retention.setMaximum(3650)
        self.retention.setValue(60)

        self.database_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.retention)


        self.database_layout.addLayout(self.database_form)

        self.retention_explanation = QLabel(self.database_group)
        self.retention_explanation.setObjectName(u"retention_explanation")
        self.retention_explanation.setWordWrap(True)

        self.database_layout.addWidget(self.retention_explanation)


        self.tasks_layout.addWidget(self.database_group)

        self.backup_group = QGroupBox(self.tasks_page)
        self.backup_group.setObjectName(u"backup_group")
        self.backup_layout = QVBoxLayout(self.backup_group)
        self.backup_layout.setObjectName(u"backup_layout")
        self.backup_form = QFormLayout()
        self.backup_form.setObjectName(u"backup_form")
        self.backup_directory_caption = QLabel(self.backup_group)
        self.backup_directory_caption.setObjectName(u"backup_directory_caption")

        self.backup_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.backup_directory_caption)

        self.backup_directory_layout = QHBoxLayout()
        self.backup_directory_layout.setObjectName(u"backup_directory_layout")
        self.backup_directory = QLineEdit(self.backup_group)
        self.backup_directory.setObjectName(u"backup_directory")

        self.backup_directory_layout.addWidget(self.backup_directory)

        self.choose_backup_directory = QPushButton(self.backup_group)
        self.choose_backup_directory.setObjectName(u"choose_backup_directory")

        self.backup_directory_layout.addWidget(self.choose_backup_directory)


        self.backup_form.setLayout(0, QFormLayout.ItemRole.FieldRole, self.backup_directory_layout)


        self.backup_layout.addLayout(self.backup_form)

        self.backup_explanation = QLabel(self.backup_group)
        self.backup_explanation.setObjectName(u"backup_explanation")
        self.backup_explanation.setWordWrap(True)

        self.backup_layout.addWidget(self.backup_explanation)

        self.copy_configuration_layout = QHBoxLayout()
        self.copy_configuration_layout.setObjectName(u"copy_configuration_layout")
        self.copy_configuration = QPushButton(self.backup_group)
        self.copy_configuration.setObjectName(u"copy_configuration")

        self.copy_configuration_layout.addWidget(self.copy_configuration)

        self.copy_configuration_space = QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.copy_configuration_layout.addItem(self.copy_configuration_space)


        self.backup_layout.addLayout(self.copy_configuration_layout)

        self.copy_result = QLabel(self.backup_group)
        self.copy_result.setObjectName(u"copy_result")
        self.copy_result.setWordWrap(True)

        self.backup_layout.addWidget(self.copy_result)

        self.copy_explanation = QLabel(self.backup_group)
        self.copy_explanation.setObjectName(u"copy_explanation")
        self.copy_explanation.setWordWrap(True)

        self.backup_layout.addWidget(self.copy_explanation)


        self.tasks_layout.addWidget(self.backup_group)

        self.pages.addTab(self.tasks_page, "")
        self.intranet_page = QWidget()
        self.intranet_page.setObjectName(u"intranet_page")
        self.intranet_layout = QVBoxLayout(self.intranet_page)
        self.intranet_layout.setObjectName(u"intranet_layout")
        self.intranet_enabled = QCheckBox(self.intranet_page)
        self.intranet_enabled.setObjectName(u"intranet_enabled")

        self.intranet_layout.addWidget(self.intranet_enabled)

        self.intranet_plugins = QLabel(self.intranet_page)
        self.intranet_plugins.setObjectName(u"intranet_plugins")
        self.intranet_plugins.setWordWrap(True)

        self.intranet_layout.addWidget(self.intranet_plugins)

        self.intranet_form = QFormLayout()
        self.intranet_form.setObjectName(u"intranet_form")
        self.intranet_port_caption = QLabel(self.intranet_page)
        self.intranet_port_caption.setObjectName(u"intranet_port_caption")

        self.intranet_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.intranet_port_caption)

        self.intranet_port = QSpinBox(self.intranet_page)
        self.intranet_port.setObjectName(u"intranet_port")
        self.intranet_port.setMinimum(1024)
        self.intranet_port.setMaximum(65535)

        self.intranet_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.intranet_port)

        self.intranet_validation_caption = QLabel(self.intranet_page)
        self.intranet_validation_caption.setObjectName(u"intranet_validation_caption")

        self.intranet_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.intranet_validation_caption)

        self.intranet_validation = QSpinBox(self.intranet_page)
        self.intranet_validation.setObjectName(u"intranet_validation")
        self.intranet_validation.setMinimum(1)
        self.intranet_validation.setMaximum(1440)

        self.intranet_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.intranet_validation)

        self.intranet_first_login_caption = QLabel(self.intranet_page)
        self.intranet_first_login_caption.setObjectName(u"intranet_first_login_caption")

        self.intranet_form.setWidget(2, QFormLayout.ItemRole.LabelRole, self.intranet_first_login_caption)

        self.intranet_first_login = QComboBox(self.intranet_page)
        self.intranet_first_login.setObjectName(u"intranet_first_login")

        self.intranet_form.setWidget(2, QFormLayout.ItemRole.FieldRole, self.intranet_first_login)

        self.intranet_second_factor_caption = QLabel(self.intranet_page)
        self.intranet_second_factor_caption.setObjectName(u"intranet_second_factor_caption")

        self.intranet_form.setWidget(3, QFormLayout.ItemRole.LabelRole, self.intranet_second_factor_caption)

        self.intranet_second_factor = QComboBox(self.intranet_page)
        self.intranet_second_factor.setObjectName(u"intranet_second_factor")

        self.intranet_form.setWidget(3, QFormLayout.ItemRole.FieldRole, self.intranet_second_factor)


        self.intranet_layout.addLayout(self.intranet_form)

        self.intranet_system_nginx = QCheckBox(self.intranet_page)
        self.intranet_system_nginx.setObjectName(u"intranet_system_nginx")

        self.intranet_layout.addWidget(self.intranet_system_nginx)

        self.intranet_explanation = QLabel(self.intranet_page)
        self.intranet_explanation.setObjectName(u"intranet_explanation")
        self.intranet_explanation.setWordWrap(True)

        self.intranet_layout.addWidget(self.intranet_explanation)

        self.intranet_addresses = QLabel(self.intranet_page)
        self.intranet_addresses.setObjectName(u"intranet_addresses")
        self.intranet_addresses.setTextFormat(Qt.TextFormat.RichText)
        self.intranet_addresses.setWordWrap(True)
        self.intranet_addresses.setOpenExternalLinks(True)
        self.intranet_addresses.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)

        self.intranet_layout.addWidget(self.intranet_addresses)

        self.intranet_running = QLabel(self.intranet_page)
        self.intranet_running.setObjectName(u"intranet_running")

        self.intranet_layout.addWidget(self.intranet_running)

        self.intranet_test_mode = QLabel(self.intranet_page)
        self.intranet_test_mode.setObjectName(u"intranet_test_mode")
        self.intranet_test_mode.setWordWrap(True)

        self.intranet_layout.addWidget(self.intranet_test_mode)

        self.intranet_space = QSpacerItem(0, 0, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.intranet_layout.addItem(self.intranet_space)

        self.pages.addTab(self.intranet_page, "")
        self.local_page = QWidget()
        self.local_page.setObjectName(u"local_page")
        self.local_layout = QVBoxLayout(self.local_page)
        self.local_layout.setObjectName(u"local_layout")
        self.pages.addTab(self.local_page, "")
        self.page_interface = QWidget()
        self.page_interface.setObjectName(u"page_interface")
        self.interface_layout = QVBoxLayout(self.page_interface)
        self.interface_layout.setObjectName(u"interface_layout")
        self.autostart = QCheckBox(self.page_interface)
        self.autostart.setObjectName(u"autostart")

        self.interface_layout.addWidget(self.autostart)

        self.single_instance = QCheckBox(self.page_interface)
        self.single_instance.setObjectName(u"single_instance")

        self.interface_layout.addWidget(self.single_instance)

        self.durations_group = QGroupBox(self.page_interface)
        self.durations_group.setObjectName(u"durations_group")
        self.durations_form = QFormLayout(self.durations_group)
        self.durations_form.setObjectName(u"durations_form")
        self.granularity_caption = QLabel(self.durations_group)
        self.granularity_caption.setObjectName(u"granularity_caption")

        self.durations_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.granularity_caption)

        self.granularity = QComboBox(self.durations_group)
        self.granularity.setObjectName(u"granularity")

        self.durations_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.granularity)

        self.next_countdown_caption = QLabel(self.durations_group)
        self.next_countdown_caption.setObjectName(u"next_countdown_caption")

        self.durations_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.next_countdown_caption)

        self.next_countdown_layout = QHBoxLayout()
        self.next_countdown_layout.setObjectName(u"next_countdown_layout")
        self.next_countdown_always = QCheckBox(self.durations_group)
        self.next_countdown_always.setObjectName(u"next_countdown_always")

        self.next_countdown_layout.addWidget(self.next_countdown_always)

        self.next_countdown = QSlider(self.durations_group)
        self.next_countdown.setObjectName(u"next_countdown")
        self.next_countdown.setOrientation(Qt.Orientation.Horizontal)

        self.next_countdown_layout.addWidget(self.next_countdown)

        self.next_countdown_value = QLabel(self.durations_group)
        self.next_countdown_value.setObjectName(u"next_countdown_value")
        self.next_countdown_value.setMinimumSize(QSize(40, 0))

        self.next_countdown_layout.addWidget(self.next_countdown_value)


        self.durations_form.setLayout(1, QFormLayout.ItemRole.FieldRole, self.next_countdown_layout)


        self.interface_layout.addWidget(self.durations_group)

        self.tables_group = QGroupBox(self.page_interface)
        self.tables_group.setObjectName(u"tables_group")
        self.tables_layout = QVBoxLayout(self.tables_group)
        self.tables_layout.setObjectName(u"tables_layout")
        self.tables_form = QFormLayout()
        self.tables_form.setObjectName(u"tables_form")
        self.table_rows_caption = QLabel(self.tables_group)
        self.table_rows_caption.setObjectName(u"table_rows_caption")

        self.tables_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.table_rows_caption)

        self.table_rows = QSpinBox(self.tables_group)
        self.table_rows.setObjectName(u"table_rows")
        self.table_rows.setMinimum(100)
        self.table_rows.setMaximum(1000000)
        self.table_rows.setSingleStep(100)
        self.table_rows.setValue(1000)

        self.tables_form.setWidget(0, QFormLayout.ItemRole.FieldRole, self.table_rows)


        self.tables_layout.addLayout(self.tables_form)

        self.table_rows_explanation = QLabel(self.tables_group)
        self.table_rows_explanation.setObjectName(u"table_rows_explanation")
        self.table_rows_explanation.setWordWrap(True)

        self.tables_layout.addWidget(self.table_rows_explanation)


        self.interface_layout.addWidget(self.tables_group)

        self.icon_group = QGroupBox(self.page_interface)
        self.icon_group.setObjectName(u"icon_group")
        self.icon_layout = QVBoxLayout(self.icon_group)
        self.icon_layout.setObjectName(u"icon_layout")
        self.icon_line = QHBoxLayout()
        self.icon_line.setObjectName(u"icon_line")
        self.preview_icon = QLabel(self.icon_group)
        self.preview_icon.setObjectName(u"preview_icon")
        self.preview_icon.setMinimumSize(QSize(48, 48))
        self.preview_icon.setMaximumSize(QSize(48, 48))

        self.icon_line.addWidget(self.preview_icon)

        self.path_icon = QLabel(self.icon_group)
        self.path_icon.setObjectName(u"path_icon")
        self.path_icon.setWordWrap(True)
        self.path_icon.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.icon_line.addWidget(self.path_icon)

        self.choose_icon = QPushButton(self.icon_group)
        self.choose_icon.setObjectName(u"choose_icon")

        self.icon_line.addWidget(self.choose_icon)

        self.default_icon = QPushButton(self.icon_group)
        self.default_icon.setObjectName(u"default_icon")

        self.icon_line.addWidget(self.default_icon)

        self.icon_line.setStretch(1, 1)

        self.icon_layout.addLayout(self.icon_line)

        self.error_icon = QLabel(self.icon_group)
        self.error_icon.setObjectName(u"error_icon")
        self.error_icon.setWordWrap(True)

        self.icon_layout.addWidget(self.error_icon)


        self.interface_layout.addWidget(self.icon_group)

        self.installation_group = QGroupBox(self.page_interface)
        self.installation_group.setObjectName(u"installation_group")
        self.installation_form = QFormLayout(self.installation_group)
        self.installation_form.setObjectName(u"installation_form")
        self.notes_caption = QLabel(self.installation_group)
        self.notes_caption.setObjectName(u"notes_caption")

        self.installation_form.setWidget(0, QFormLayout.ItemRole.LabelRole, self.notes_caption)

        self.notes_layout = QHBoxLayout()
        self.notes_layout.setObjectName(u"notes_layout")
        self.notes = QLineEdit(self.installation_group)
        self.notes.setObjectName(u"notes")

        self.notes_layout.addWidget(self.notes)

        self.choose_notes = QPushButton(self.installation_group)
        self.choose_notes.setObjectName(u"choose_notes")

        self.notes_layout.addWidget(self.choose_notes)


        self.installation_form.setLayout(0, QFormLayout.ItemRole.FieldRole, self.notes_layout)

        self.team_link_caption = QLabel(self.installation_group)
        self.team_link_caption.setObjectName(u"team_link_caption")

        self.installation_form.setWidget(1, QFormLayout.ItemRole.LabelRole, self.team_link_caption)

        self.team_link = QLineEdit(self.installation_group)
        self.team_link.setObjectName(u"team_link")
        self.team_link.setPlaceholderText(u"https://\u2026")

        self.installation_form.setWidget(1, QFormLayout.ItemRole.FieldRole, self.team_link)

        self.installation_explanation = QLabel(self.installation_group)
        self.installation_explanation.setObjectName(u"installation_explanation")
        self.installation_explanation.setWordWrap(True)

        self.installation_form.setWidget(2, QFormLayout.ItemRole.SpanningRole, self.installation_explanation)


        self.interface_layout.addWidget(self.installation_group)

        self.pages.addTab(self.page_interface, "")

        self.arrangement.addWidget(self.pages)

        self.buttons = QDialogButtonBox(PreferencesWindow)
        self.buttons.setObjectName(u"buttons")
        self.buttons.setStandardButtons(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Ok)

        self.arrangement.addWidget(self.buttons)

#if QT_CONFIG(shortcut)
        self.silence_threshold_caption.setBuddy(self.silence_threshold)
        self.maximum_caption.setBuddy(self.maximum)
        self.entry_position_caption.setBuddy(self.entry_position)
        self.output_position_caption.setBuddy(self.output_position)
        self.recede_caption.setBuddy(self.recede)
        self.peak_limit_caption.setBuddy(self.peak_limit)
        self.dead_air_duration_caption.setBuddy(self.dead_air_duration)
        self.dead_air_threshold_caption.setBuddy(self.dead_air_threshold)
        self.daily_caption.setBuddy(self.daily)
        self.retention_caption.setBuddy(self.retention)
        self.backup_directory_caption.setBuddy(self.backup_directory)
        self.intranet_port_caption.setBuddy(self.intranet_port)
        self.intranet_validation_caption.setBuddy(self.intranet_validation)
        self.intranet_first_login_caption.setBuddy(self.intranet_first_login)
        self.intranet_second_factor_caption.setBuddy(self.intranet_second_factor)
        self.granularity_caption.setBuddy(self.granularity)
        self.next_countdown_caption.setBuddy(self.next_countdown)
        self.table_rows_caption.setBuddy(self.table_rows)
        self.notes_caption.setBuddy(self.notes)
        self.team_link_caption.setBuddy(self.team_link)
#endif // QT_CONFIG(shortcut)

        self.retranslateUi(PreferencesWindow)

        QMetaObject.connectSlotsByName(PreferencesWindow)
    # setupUi

    def retranslateUi(self, PreferencesWindow):
        PreferencesWindow.setWindowTitle(QCoreApplication.translate("PreferencesWindow", u"Preferences", None))
        self.silence_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Silence detection", None))
        self.silence_threshold_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Silence threshold", None))
#if QT_CONFIG(tooltip)
        self.silence_threshold.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Peak level below which the start and the end of a sound are a silence; 0 dB is the full scale", None))
#endif // QT_CONFIG(tooltip)
        self.silence_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"The full audit measures the silences at the start and at the end of each file at this threshold; changing it launches a full audit. A bank, or a sound, chooses to be played without its silences.", None))
        self.crossfades_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Durations of the fades", None))
        self.maximum_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Maximum duration", None))
#if QT_CONFIG(tooltip)
        self.maximum.setToolTip(QCoreApplication.translate("PreferencesWindow", u"The longest crossfade that the cards offer", None))
#endif // QT_CONFIG(tooltip)
        self.has_start.setText(QCoreApplication.translate("PreferencesWindow", u"Default &start", None))
#if QT_CONFIG(tooltip)
        self.has_start.setToolTip(QCoreApplication.translate("PreferencesWindow", u"The start crossfade of a sound that has none set, and that its bank does not set", None))
#endif // QT_CONFIG(tooltip)
        self.has_end.setText(QCoreApplication.translate("PreferencesWindow", u"Default &end", None))
#if QT_CONFIG(tooltip)
        self.has_end.setToolTip(QCoreApplication.translate("PreferencesWindow", u"The end crossfade of a sound that has none set, and that its bank does not set", None))
#endif // QT_CONFIG(tooltip)
        self.position_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Position of the fades, for a sound played without its silences", None))
#if QT_CONFIG(tooltip)
        self.position_group.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Where the fades fall compared to the detected start and end of a sound played without its silences, whatever its bank", None))
#endif // QT_CONFIG(tooltip)
        self.entry_position_caption.setText(QCoreApplication.translate("PreferencesWindow", u"The fade-in, at the detected start", None))
        self.output_position_caption.setText(QCoreApplication.translate("PreferencesWindow", u"The fade-out, at the detected end", None))
        self.recede_caption.setText(QCoreApplication.translate("PreferencesWindow", u"Fades moved back into the sound, for lack of silence", None))
#if QT_CONFIG(tooltip)
        self.recede.setToolTip(QCoreApplication.translate("PreferencesWindow", u"A fade that falls in a silence shorter than itself moves back into the sound to keep its duration. Manual editing: the playback, the fade point or the fade position is set by hand for this sound.", None))
#endif // QT_CONFIG(tooltip)
#if QT_CONFIG(tooltip)
        self.place_demonstration.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Demonstration: a sound of 30 s, with silences of 3 s at the start and 4 s at the end, removed on air, with the default crossfades entered", None))
#endif // QT_CONFIG(tooltip)
        self.demonstration_legend.setText("")
        self.peak_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Peak and crossfades", None))
        self.peak_limit_caption.setText(QCoreApplication.translate("PreferencesWindow", u"Peak &limit", None))
#if QT_CONFIG(tooltip)
        self.peak_limit.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Peak level above which the dynamics count as a peak, within 10 seconds of the sound's silences: a fade-in ends before the first one, a fade-out starts after the last one; 0 dB is the full scale. A sound can choose its own.", None))
#endif // QT_CONFIG(tooltip)
        self.explanation.setText(QCoreApplication.translate("PreferencesWindow", u"OK saves the service settings. Machin player takes the default durations of the crossfades from the next sound on, and its other settings when it starts: if the broadcast service runs, OK then restarts it, with the password of an administrator; refused, the former settings come back.", None))
        self.pages.setTabText(self.pages.indexOf(self.page_crossfades), QCoreApplication.translate("PreferencesWindow", u"Sound adjustments", None))
        self.clipping_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Clipping", None))
        self.clipping.setText(QCoreApplication.translate("PreferencesWindow", u"Show the clipping light of the On air tab", None))
#if QT_CONFIG(tooltip)
        self.clipping.setToolTip(QCoreApplication.translate("PreferencesWindow", u"The \u201cClipping\u201d light of the On air column, above the VU meter; the VU meter always shows the peaks.", None))
#endif // QT_CONFIG(tooltip)
        self.device_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Sound cards", None))
        self.audio_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"Machin player takes the output type and the on-air card at its next start; without an on-air card, it refuses to broadcast. The pre-listen can never use the on-air card: the one it uses, set in File \u2192 Interface preferences\u2026, is greyed out here. \u201cTest\u201d plays 2 seconds of test sound on the card of its line.", None))
        self.dead_air_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Dead air in a sound, on air", None))
#if QT_CONFIG(tooltip)
        self.dead_air_fallback.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Ticked, a dead air moves on to the next sound, or to the fallback of a stream; otherwise, it is only noted in the log", None))
#endif // QT_CONFIG(tooltip)
        self.dead_air_fallback.setText(QCoreApplication.translate("PreferencesWindow", u"Move on to the next sound, or to the fallback of a s&tream", None))
        self.dead_air_duration_caption.setText(QCoreApplication.translate("PreferencesWindow", u"D&uration of a dead air", None))
#if QT_CONFIG(tooltip)
        self.dead_air_duration.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Duration for which a playing sound must stay below the dead air level", None))
#endif // QT_CONFIG(tooltip)
        self.dead_air_threshold_caption.setText(QCoreApplication.translate("PreferencesWindow", u"Dead air &level", None))
#if QT_CONFIG(tooltip)
        self.dead_air_threshold.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Peak level below which a playing sound no longer gives any sound; 0 dB is the full scale", None))
#endif // QT_CONFIG(tooltip)
        self.dead_air_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"A sound that stays this duration below this level, while it plays, is noted in the log. Ticked, a file at once leaves the on-air output to the next sound, and a stream to its fallback, until its sound comes back. It is not a silence, at the start or at the end of a file. Machin player takes these settings at its next start.", None))
        self.pages.setTabText(self.pages.indexOf(self.page_audio), QCoreApplication.translate("PreferencesWindow", u"Audio", None))
        self.daily_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Daily task", None))
        self.daily_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Starting at", None))
        self.daily_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"Every day from this hour, Machin purge erases from the database what exceeds the expiry duration, then the full audit checks the sounds; a task missed, computer off, runs as soon as it starts again. The quick indexing runs every hour. Nothing to restart, and no password: the timers read this hour each time.", None))
        self.database_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Database", None))
        self.retention_caption.setText(QCoreApplication.translate("PreferencesWindow", u"Expiry &duration", None))
        self.retention.setSuffix(QCoreApplication.translate("PreferencesWindow", u" days", None))
        self.retention_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"Machin purge erases from the database the plays of the airplay and the lines of the log older than this duration, the sounds, banks, sequences and events deleted for longer, and the sounds whose file has been missing for longer. It never touches the sound files.", None))
        self.backup_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Backup", None))
        self.backup_directory_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Backup directory", None))
        self.choose_backup_directory.setText(QCoreApplication.translate("PreferencesWindow", u"Choose\u2026", None))
        self.backup_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"Maintenance \u2192 Export the database\u2026 and the database maintenance write their backup here, in a file named after its date and time. On a new computer, or after a reinstallation, ./install.sh offers to restore one into the new database.", None))
        self.copy_configuration.setText(QCoreApplication.translate("PreferencesWindow", u"Copy machincast.toml\u2026", None))
        self.copy_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"The configuration file, copied elsewhere, for instance on a USB key, under a name dated like the backups: with a backup of the database, it is all that a new computer needs to start again.", None))
        self.pages.setTabText(self.pages.indexOf(self.tasks_page), QCoreApplication.translate("PreferencesWindow", u"Tasks", None))
        self.intranet_enabled.setText(QCoreApplication.translate("PreferencesWindow", u"Switch on the &intranet server", None))
        self.intranet_port_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Port", None))
        self.intranet_validation_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Validation of a connection within", None))
        self.intranet_validation.setSuffix(QCoreApplication.translate("PreferencesWindow", u" min", None))
        self.intranet_first_login_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&First connection", None))
#if QT_CONFIG(tooltip)
        self.intranet_first_login.setToolTip(QCoreApplication.translate("PreferencesWindow", u"How the first connection of a browser, by name and password, becomes a valid session", None))
#endif // QT_CONFIG(tooltip)
        self.intranet_second_factor_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Second factor", None))
#if QT_CONFIG(tooltip)
        self.intranet_second_factor.setToolTip(QCoreApplication.translate("PreferencesWindow", u"What each connection goes through after the password, even from a known browser", None))
#endif // QT_CONFIG(tooltip)
        self.intranet_system_nginx.setText(QCoreApplication.translate("PreferencesWindow", u"Go through the &nginx of the computer, instead of one of its own", None))
#if QT_CONFIG(tooltip)
        self.intranet_system_nginx.setToolTip(QCoreApplication.translate("PreferencesWindow", u"For a computer that already serves other sites with nginx: the intranet keeps its port and its certificate. This nginx must be running; MachinCast never starts nor stops it.", None))
#endif // QT_CONFIG(tooltip)
        self.intranet_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"Off by default. Switched on, with the broadcast service installed, Machin webserver serves the intranet and its API to the other computers of the network, in HTTPS only, even on a simple IP address; without a certificate given in machincast.toml, it generates a self-signed one. Only the accounts of the API tab connect. The first connection of a browser goes through the validation chosen here: by default, it is accepted at the studio desk, which then gives a 6-digit code, within the time set here.", None))
        self.pages.setTabText(self.pages.indexOf(self.intranet_page), QCoreApplication.translate("PreferencesWindow", u"Intranet", None))
        self.pages.setTabText(self.pages.indexOf(self.local_page), QCoreApplication.translate("PreferencesWindow", u"Local preferences", None))
        self.autostart.setText(QCoreApplication.translate("PreferencesWindow", u"Start the graphical interface when this user logs in on this computer", None))
#if QT_CONFIG(tooltip)
        self.single_instance.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Launched again on the same screen, the interface already open comes back to the front. Applies from the next launch.", None))
#endif // QT_CONFIG(tooltip)
        self.single_instance.setText(QCoreApplication.translate("PreferencesWindow", u"Single instance of the interface (avoids opening it twice)", None))
        self.durations_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Duration settings", None))
        self.granularity_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Precision of the settings", None))
#if QT_CONFIG(tooltip)
        self.granularity.setToolTip(QCoreApplication.translate("PreferencesWindow", u"The step of all the crossfades of the interface", None))
#endif // QT_CONFIG(tooltip)
        self.next_countdown_caption.setText(QCoreApplication.translate("PreferencesWindow", u"Countdown of the next sound", None))
#if QT_CONFIG(tooltip)
        self.next_countdown_caption.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Seconds before the start of the next sound when the On air tab shows its countdown.", None))
#endif // QT_CONFIG(tooltip)
        self.next_countdown_always.setText(QCoreApplication.translate("PreferencesWindow", u"always", None))
#if QT_CONFIG(tooltip)
        self.next_countdown.setToolTip(QCoreApplication.translate("PreferencesWindow", u"From 1 minute to 0 seconds, by the second.", None))
#endif // QT_CONFIG(tooltip)
        self.tables_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Tables of the cards", None))
        self.table_rows_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Rows loaded at a time", None))
        self.table_rows_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"The sounds of a bank, the items of a sequence or an event, and the Sounds list are loaded this many at a time: the rest comes as you scroll down. A higher number can strongly slow down the interface with a very large number of sounds.", None))
        self.icon_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Application icon", None))
#if QT_CONFIG(tooltip)
        self.icon_group.setToolTip(QCoreApplication.translate("PreferencesWindow", u"The icon of the MachinCast windows, of its shortcut in the applications menu and on the desktop, and of the taskbar.", None))
#endif // QT_CONFIG(tooltip)
        self.choose_icon.setText(QCoreApplication.translate("PreferencesWindow", u"&Choose an image\u2026", None))
#if QT_CONFIG(tooltip)
        self.choose_icon.setToolTip(QCoreApplication.translate("PreferencesWindow", u"An SVG, PNG or JPEG image, preferably square", None))
#endif // QT_CONFIG(tooltip)
        self.default_icon.setText(QCoreApplication.translate("PreferencesWindow", u"MachinCast icon", None))
#if QT_CONFIG(tooltip)
        self.default_icon.setToolTip(QCoreApplication.translate("PreferencesWindow", u"Go back to the MachinCast icon", None))
#endif // QT_CONFIG(tooltip)
        self.installation_group.setTitle(QCoreApplication.translate("PreferencesWindow", u"Your installation", None))
        self.notes_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Document", None))
        self.choose_notes.setText(QCoreApplication.translate("PreferencesWindow", u"Choose the document\u2026", None))
        self.team_link_caption.setText(QCoreApplication.translate("PreferencesWindow", u"&Team link", None))
        self.installation_explanation.setText(QCoreApplication.translate("PreferencesWindow", u"Help \u2192 Your installation\u2026 opens this editable document, created from a template if it is missing; empty, the one on the desktop. Help \u2192 Team link\u2026 opens this address in the web browser: a local cloud, a Gitlab, a Jira\u2026", None))
        self.pages.setTabText(self.pages.indexOf(self.page_interface), QCoreApplication.translate("PreferencesWindow", u"Interface", None))
    # retranslateUi

