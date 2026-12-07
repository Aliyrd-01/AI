# Отчёт агента по репозиторию

- Baseline: FAILED
- После правок: PASSED

# Отчёт о тестировании и исправлении багов

## Исходное состояние тестов
Запуск `pytest` показал 3 неудачных теста и 5 успешных:
- `test_add_item_accumulates_existing`: Ожидаемое количество 5, получено 3. (Баг: перезапись вместо накопления)
- `test_remove_item_rejects_negative_stock`: Ожидаемое исключение `ValueError`, но оно не было выброшено. (Баг: отсутствие проверки на отрицательный остаток)
- `test_total_value_missing_price`: Ожидаемое исключение `ValueError`, но получен `KeyError`. (Баг: отсутствие обработки отсутствующей цены)

## Найденные баги

1. **Файл:** `inventory.py`, **Функция:** `add_item`
   - **Баг:** При добавлении товара функция не прибавляет к существующему количеству, а полностью перезаписывает значение.
   - **Исправление:** Заменить `stock[name] = qty` на `stock[name] = stock.get(name, 0) + qty`.

2. **Файл:** `inventory.py`, **Функция:** `remove_item`
   - **Баг:** Функция не проверяет, что после списания количество не станет отрицательным, и не выбрасывает исключение `ValueError`.
   - **Исправление:** Добавить проверку `if stock[name] < qty:` и выбросить `ValueError` до изменения значения.

3. **Файл:** `pricing.py`, **Функция:** `total_value`
   - **Баг:** Функция падает с ошибкой `KeyError`, если цена товара отсутствует в словаре `prices`.
   - **Исправление:** Проверить наличие ключа `name` в `prices` и выбрасывать `ValueError` при его отсутствии.

## Изменения по файлам (Diff)

### inventory.py
```diff
--- a/inventory.py
+++ b/inventory.py
@@ -5,13 +5,15 @@
 
 def add_item(stock, name, qty):
     """Добавить qty единиц товара name на склад."""
-    stock[name] = qty
+    stock[name] = stock.get(name, 0) + qty
 
 
 def remove_item(stock, name, qty):
     """Списать qty единиц товара name со склада."""
     if name not in stock:
         raise KeyError(name)
+    if stock[name] < qty:
+        raise ValueError("not enough stock to remove")
     stock[name] -= qty
     return stock[name]
```

### pricing.py
```diff
--- a/pricing.py
+++ b/pricing.py
@@ -5,6 +5,8 @@
     """Сумма qty * price по всем позициям склада."""
     total = 0.0
     for name, qty in stock.items():
+        if name not in prices:
+            raise ValueError
         total += qty * prices[name]
     return total
```

## Финальный результат pytest
Все тесты пройдены успешно:
```
........                                                                 [100%]
8 passed in 0.07s
```