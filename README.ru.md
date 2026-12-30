# WOBKEY Crush 80 Reboot Pro RGB — прошивка NativeHeld

[English](README.md)

Воспроизводимые патчи для **WOBKEY Crush 80 Reboot Pro RGB** на основе
официальной прошивки WOBLAB от 2026-06-18, USB-версия **0108**.

**[Скачать NativeHeld v1.5.3](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.3)** ·
[Установка, выбор источника подсветки и откат](docs/DYNAMIC-LIGHTING.ru.md)

**Full Board RGB:** по USB доступны все 109 адресов светодиодов, включая
12 на боковых полосах и пять в логотипе. В Windows 11 рекомендуем
[SignalRGB через динамическое освещение Windows](docs/DYNAMIC-LIGHTING.ru.md#signalrgb-через-динамическое-освещение-windows).
Устанавливать `Crush80.js` не нужно. В SignalRGB откройте **Настройки →
Конфликты → Windows Dynamic Lighting** и выключите **Disable on Supported Devices**
(автоматическое отключение динамического освещения). В Windows включите
динамическое освещение для Crush 80 и поставьте SignalRGB первым в списке
фоновых приложений, управляющих подсветкой.

Альтернатива — [плагин для прямого управления по USB](docs/DYNAMIC-LIGHTING.ru.md#прямое-управление-по-usb).
Он добавляет **LED Check** и **Performance Mode**. Сменить режим можно без перепрошивки.

**Новое в v1.5.3:** удерживайте **Fn + пробел**, чтобы увидеть заряд на
клавишах **1–0** поверх подсветки Windows или SignalRGB. Отпустите пробел,
и на цифровом ряду снова появится текущий эффект. Если меняли раскладку
в VIA, удерживайте **BATTERY STATUS** (`BATTST`). USB-плагин не изменился.

> **В v1.5.3 отключено воспроизведение макросов VIA.** Если оно нужно, выберите
> [preview.1 с SignalRGB](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.4.0-preview.1)
> или v1.3.4. Каждая прошивка сбрасывает настройки. **Уже установлена v1.5.2
> (`89c29ded`)?** Сразу переходите на v1.5.3.

[**NativeHeld v1.3.4**](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/tree/v1.3.4)
исправляет гонку, из-за которой при одновременных нажатиях клавиатура могла
пропустить отпускание клавиши по **USB, Bluetooth и 2,4 ГГц**. Менять назначения
в раскладке не нужно.

**Сопряжение:** в режиме Bluetooth выберите
канал через **Fn + 1/2/3**, затем удерживайте **Fn** и ту же цифру около
трёх секунд до быстрого мигания индикатора. В режиме 2,4 ГГц удерживайте **Fn + 4**.

**Экспериментальная версия, проверенная на одной клавиатуре. Это не полный порт QMK.**
Перед использованием прочитайте [границы проверки и ограничения](docs/NATIVEHELD.md).

## Что исправляет NativeHeld

Штатная прошивка в macOS накладывает жёсткую трансляцию модификаторов и F-ряда
поверх назначений VIA. Патчи позволяют управлять результатом через раскладку:

- Базовый слой Windows — **0**, Mac — **2**. Заводская Fn включает слой **1**
  в обоих режимах. Для отдельного Fn-слоя Mac назначьте `MO(3)` на слое **2**.
  В версию входит [исправление заводской Fn](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/issues/1)
  из v1.3.1.
- Сначала проверяются явно включённые слои от старшего к младшему. `KC_TRNS`
  пропускает назначение и продолжает поиск, затем проверяется база ОС или `DF`,
  затем слой 0. `KC_NO` останавливает поиск.
- Полный набор операторов слоёв QMK/VIA: `MO`, `TG`, `TO`, `DF`, `OSL`
  (One-Shot Layer), `TT` (Tap-Toggle), `LM(layer, mod)` и `FN_MO13` / `FN_MO23` Tri-Layer.
- Tap-Hold клавиши `MT(mod, kc)` (`0x2000..0x3FFF`) и `LT(layer, kc)`
  (`0x4000..0x43FF`) с порогом 200 мс, автоповтором **Quick Tap** (`Tap -> Hold`
  в пределах 200 мс удерживает `kc`), `HOLD_ON_OTHER_KEY_PRESS` для `LT` и
  двусторонним rolling-safe **Permissive Hold** для `MT`.
- Режим **Caps Word** (`Both Shifts` `KC_LSFT + KC_RSFT` или `0x7C73` `CW_TOGG`):
  автоматически зажимает `Shift` для `A..Z` и `-` (`_`), сохраняет режим на
  цифрах `1..0`, `Backspace` и `Delete`, и выключается на `Space` или других клавишах.
- One-Shot модификаторы `OSM(mod)` (`0x52A0..0x52BF`) с накоплением цепочки и
  переходом в обычное удержание, а также `KC_GESC` (`0x7C16`: `Esc` обычно,
  `~` / `` ` `` при `Shift` / `GUI`).
- Нативные сочетания `QK_MODS` удерживают модификаторы и основную клавишу до
  отпускания физической кнопки. Если отпустить Fn первым, отпускается именно
  действие, выбранное при нажатии.
- Общий модификатор или код клавиши остаётся нажатым, пока его использует хотя
  бы одна удерживаемая кнопка или другое активное действие.
- Включён и обслуживается на каждой итерации главного цикла аппаратный Watchdog
  Telink B91 (`0x8014014C = 0x0B700000` ~4.0 с, `0x80140142 = 0x80`).
- Если перебрать несколько эффектов, удерживая Fn, прошивка сохранит настройки
  один раз при отпускании Fn.
- Поддерживаются раскладка VIA, энкодер, RGB и хранение 16 макросов.
  В v1.5.3 макросы можно редактировать и экспортировать, но они не воспроизводятся.

В проверенной Mac-раскладке используются Shift+GUI+5, Ctrl+GUI+Q, GUI+Q,
Ctrl+Up и GUI+Space, а также `MT`, `LT`, `OSL` и `OSM`.

## Какую версию выбрать

| Версия | Возможности |
|---|---|
| [NativeHeld v1.5.3](docs/DYNAMIC-LIGHTING.ru.md) | Индикация заряда и блокировок поверх внешней подсветки. Без воспроизведения макросов VIA. |
| [NativeHeld v1.5.2](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.2) | Исправлено зависание анимаций Windows Dynamic Lighting. Обязательный шаг перед v1.5.3. |
| [NativeHeld v1.5.1](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.1) | Отдельные группы для боковых полос и логотипа в Windows API. SignalRGB через Windows или USB-плагин. Без воспроизведения макросов VIA. |
| [NativeHeld v1.5.0](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.5.0) | Full Board RGB. Обязательный шаг перед установкой v1.5.1. |
| [NativeHeld v1.4.1](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.4.1) | Только поле клавиш. Обязательный промежуточный шаг при установке v1.5.3. |
| [v1.4.0-preview.1](docs/PER-KEY-RGB.ru.md) | SignalRGB и воспроизведение макросов VIA. Обязательный промежуточный шаг при установке v1.4.0. |
| [NativeHeld v1.3.4](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/tree/v1.3.4) | Воспроизведение макросов VIA, исправления обработки отпусканий, сопряжения, RGB и заводской Fn, слои QMK/VIA, Tap-Hold, Caps Word, удержания `QK_MODS` и аппаратный Watchdog. |
| [NativeHeld preview](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.1.0-nativeheld-preview.2) | Предыдущая сборка: macOS-слои, прозрачные клавиши Fn-слоя, сочетания `QK_MODS` и заменённые обработчики VIA/макросов. |
| [RC2](https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware/releases/tag/v1.0.0-rc2) | Предыдущее исправление macOS-слоёв и F-ряда. Сохраняет штатный обработчик VIA; нативных `QK_MODS` и `KC_TRNS` нет. |

В ZIP-архиве v1.5.3 есть прошивальщик, все три версии плагина, образы для обновления и отката,
эталонные ELF, манифесты и контрольные суммы.
**ELF предназначен для анализа, не для прошивки.** Автоматические архивы
исходников GitHub содержат код патча, сборщик, тесты и документацию.
Оригинальная прошивка производителя остаётся проприетарной: здесь опубликованы
исходники патча и заменённых компонентов, а не всей заводской прошивки.

## Установка NativeHeld v1.5.3 по USB

Сохраните настройки и проверьте CRC устройства командой `python3 tools/crush80.py info`.
Следуйте [инструкции](docs/DYNAMIC-LIGHTING.ru.md#установка) по порядку:
**v1.3.4 → v1.4.0-preview.1 → v1.4.0 → v1.4.1 → v1.5.0 → v1.5.1 → v1.5.2 → v1.5.3**. Проверяйте CRC после каждого шага.
Если установлена более ранняя поддерживаемая прошивка, начните с v1.3.4 ниже.

### Установка v1.3.4 с более ранней поддерживаемой прошивки

1. Экспортируйте раскладку и макросы из VIA, запишите настройки RGB.
   **OTA сбрасывает настройки.**
2. Используйте распакованный ZIP-архив v1.5.3 либо клонируйте тег:

   ```bash
   git clone --branch v1.5.3 --depth 1 \
     https://github.com/tarzst/wobkey-crush80-reboot-pro-firmware.git
   cd wobkey-crush80-reboot-pro-firmware
   ```

3. Нужны Python 3 и системная библиотека HIDAPI. На macOS: `brew install hidapi`.
   Python-пакеты не требуются: прошиватор обращается к HIDAPI напрямую.
   На Linux пользователю также нужен доступ к HID-устройству клавиатуры.
4. Подключите клавиатуру кабелем в проводном режиме, закройте VIA и другие
   приложения, использующие её HID-интерфейсы. Из каталога репозитория выполните:

   ```bash
   python3 tools/crush80.py info
   python3 tools/crush80.py flash \
     firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin --yes
   ```

Прошиватор проверяет точный хеш образа и разрешённый исходный CRC, ждёт
подтверждения OTA и после перезапуска проверяет CRC **94381247** на новом
соединении. Неизвестные образы и исходные версии отклоняются. Список переходов
и границы их аппаратной проверки описаны в [политике прошивки](docs/NATIVEHELD.md#flasher-policy).
Продолжайте по [инструкции v1.5.3](docs/DYNAMIC-LIGHTING.ru.md#установка) или остановитесь на v1.3.4.
Восстановите настройки после последнего обновления и проверьте назначения.
В [usevia.app](https://usevia.app/) на вкладке **DESIGN** (с выключенным тумблером
`Use V2 definitions (deprecated)`) загрузите [`via/Crush80-RGB-USB.json`](via/Crush80-RGB-USB.json)
для проводного режима (`0x320F:0x5055`) или [`via/Crush80-RGB-2.4G.json`](via/Crush80-RGB-2.4G.json)
для ресивера 2.4 ГГц (`0x320F:0x5088`).

Для проверки пакетов без открытия устройства:

```bash
python3 tools/crush80.py dry-run \
  firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin
```

С v1.3.4 допускается откат на официальную 0108, RC2 и v1.3.3.
С v1.5.3 [откатывайтесь через v1.5.2, v1.5.1, v1.5.0, v1.4.1, v1.4.0 и preview.1](docs/DYNAMIC-LIGHTING.ru.md#откат).
Для программного отката нужен работающий OTA-интерфейс. Если клавиатура
перестанет определяться, восстановление программным способом не гарантируется.

## Проверки и известные ограничения

На одной клавиатуре с v1.5.3 по USB владелец подтвердил работу индикации
батареи при внешнем управлении подсветкой. В эмуляторе проверили LampArray
и протокол USB-плагина, в том числе возврат к статичному цвету.

На одной клавиатуре с v1.5.2 по USB анимации работали без прежних зависаний.
Windows показала минимальный интервал обновления 33,333 мс. Фактическую
частоту обновления светодиодов не измеряли.

На v1.5.1 эффект **Screen Ambience** в SignalRGB 2.5.86 работал через динамическое
освещение Windows без пользовательского плагина на клавишах, обеих полосах и логотипе.
Приложение Windows задало цвет всем 109 светодиодам, затем отдельно
полосам и логотипу. После выхода штатный эффект снова охватил все зоны.
На той же клавиатуре с v1.5.0 проверили «Радугу» Windows и захват экрана
SignalRGB на клавишах, обеих полосах и логотипе. С прошивкой v1.4.1 VIA
открылась при работающем SignalRGB.
См. [ограничения подсветки](docs/DYNAMIC-LIGHTING.ru.md#проверки-и-ограничения).

На v1.3.4 владелец проверил одновременные нажатия по беспроводной связи
и не заметил роста задержки. Ввод по USB проверен на промежуточной сборке
с тем же кодом отправки по USB. Гонку воспроизвели и проверили исправление
в эмуляторе. Инструментальных замеров задержки не проводили.

Владелец подтвердил **повторное сопряжение по Bluetooth** на одной клавиатуре
с v1.3.3. Сопряжение **2,4 ГГц** проверено только в эмуляторе. Исправления
подсветки из v1.3.2 проверены на этой клавиатуре по USB, Bluetooth и 2,4 ГГц.

- Не проверены на железе все варианты сна, переполнения и вложенных прерываний.
- Исправление байта 511 проверено офлайн. Аппаратный бэкап уже содержал там
  ноль, поэтому чтение обратно не было независимой проверкой исправления.

Подробности: [описание NativeHeld, сборки и проверок](docs/NATIVEHELD.md).

## Идентификаторы прошивок

| Образ | SHA-256 | OTA CRC |
|---|---|---|
| [NativeHeld v1.5.3](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.3.bin) | `fb2df1869fd6c2dbe87ca93b13b34f6d9305f94be2512f9729bd408f88fcb317` | `4b26232d` |
| [NativeHeld v1.5.2](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.2.bin) | `7fb45d7264a5252e48fd61126478119b9b5dce5a272ca6ff30bdf3292df1641a` | `89c29ded` |
| [NativeHeld v1.5.1](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.1.bin) | `3fadcedf7ce3c33ed1bf59a3e9c28bb25797de0e44c3af9f2546ee06211fdc05` | `d9059e31` |
| [NativeHeld v1.5.0](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.5.0.bin) | `85b401b26160960bb445f539f724485e6364180a3d7dc455e58e53fcfda10b9f` | `fd280b1b` |
| [NativeHeld v1.4.1](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.1.bin) | `01a12c2b856abe08be0db95afb7e6b9f65f2e458fca0d260f259df418b62c622` | `29740187` |
| [LampArray v1.4.0](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0.bin) | `02ed7090e7a901120d1b55b01a03ffbfee45df20d07cc2de04fe7950ef567f2e` | `0f7ea785` |
| [SignalRGB v1.4.0-preview.1](firmware/patched/Crush80-RGB-0108-NativeHeld-v1.4.0-preview.1.bin) | `f69774642c196a2479f4e62a1304d2fdb23d74f10f6ca3e4a0912eadc6ebadea` | `ac97b4fa` |
| [NativeHeld v1.3.4 (2026-12-28)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261228.bin) | `21adda8ce3c2e8affb2322f95d2e54e25b34361332e183d757dca9d6237811bf` | `94381247` |
| [NativeHeld v1.3.3 (2026-12-18)](firmware/patched/Crush80-RGB-0108-NativeHeld-PairHold-20261218.bin) | `4ac22516b72b93a33252f7a7e2e1c72a115c635e93e0192b70eac9d2d0fdc95f` | `2e715951` |
| [NativeHeld v1.3.2 (2026-12-18)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261218.bin) | `47b6da37c37bfc507846d2238c152b1868af8e1232642049065360cdcc589c90` | `d852d17a` |
| [NativeHeld v1.3.1 (2026-12-17)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261217.bin) | `add4d16cddd9d1dc402ffbd9f76773073b3e020e8cba4bcbff6203772a223245` | `0b43de9a` |
| [NativeHeld v1.3.0 (2026-11-01)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261101.bin) | `3b6c6755b1a3b263d6e55c2a4415d7e91689ac43f897b3be970b236ef970de3a` | `2f4f4974` |
| [NativeHeld preview.2 (2026-10-31)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261031.bin) | `46c51d50748dcef47c0e1bf2b0460bf2441e626ed8f4cf73eec2498ce6c363d0` | `239d8875` |
| [NativeHeld preview.1 (2026-10-21)](firmware/patched/Crush80-RGB-0108-NativeHeld-20261021.bin) | `7d154c51564138a5e2307d5da40b66a432452628b826592a73795d078ed49e35` | `350ad5c5` |
| [RC2](firmware/patched/Crush80-RGB-20260618-MacLayers-RC2.bin) | `7663f2fc7357ce3f4ae7f1331577c8e0f2a1bd0f7b1c038a89a6efab31ce7d88` | `fe1aa4c2` |
| [Официальная 0108](firmware/official/Crush80-RGB-20260618-official.bin) | `b1dcb56d42c0a2fad1006d572392630a5d4c15f92b63f1701784f732426886da` | `ca2d85dc` |

## Сборка и тесты

Проверка v1.5.3 без компилятора: `python3 src/indicators.py --verify`.
Для сборки базовой v1.3.4 и всех патчей подсветки добавьте эталонный RISC-V GCC в `PATH`:

```bash
python3 src/build_nativeheld.py
python3 src/build_perkey.py
python3 src/lamparray.py
python3 src/c8usb.py
python3 src/fullboard.py
python3 src/lamp_purposes.py
python3 src/indicators.py
```

Сборщик требует точного совпадения хешей секций и итогового образа с проверенной
версией. Инструменты и размещение кода описаны в
[NATIVEHELD.md](docs/NATIVEHELD.md#reproduce-from-c-and-assembly).

Воспроизведение предыдущего патча RC2:

```bash
python3 src/build_firmware.py \
  firmware/official/Crush80-RGB-20260618-official.bin \
  /tmp/Crush80-RGB-20260618-MacLayers-RC2.bin
```

Публичные тесты проверяют артефакты и сценарии C-кода на хосте:

```bash
python3 -m unittest discover -s tests -v
```

История и детали: [технический отчёт RC2](docs/TECHNICAL.ru.md),
[план разработки](docs/VIA-ROADMAP.ru.md) и [контекст проекта](CONTEXT.md).
