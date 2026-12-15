# Character Runtime · 互動故事的分輪線索

玩家把一只懷錶遞給修錶師。第一輪，修錶師只看得到錶殼上的撬痕。等玩家回應過一次，系統才把內蓋刻字放進角色的輸入。角色知道刻字的那一刻，玩家的線索簿還是空的。

這個離線示範把兩個決定分開處理。**何時讓角色知道線索？何時把線索記進玩家進度？** 兩輪對話就能看出差別。

另有一份 [角色記憶的微調實驗與單卡量測](EVALUATION.md)。其中一版把 24 題中誤稱已儲存的次數從 15 次降到 2 次，卻會在付款尚未確認時宣稱方案已開通。可以直接用 [匿名紀錄](measurements.json) 重算三個版本為何都沒採用。

**English.** This offline example separates what a character may see from what a player has discovered. A watchmaker gets the engraving on turn two. A proposed story update must then cite dialogue from that turn. The tests include a counterexample where a real quote is irrelevant to the story.

## 執行

使用 Python 3.12 以上版本，在專案目錄執行以下指令。只用標準函式庫，無須連線、模型或 API 金鑰。

```sh
python -X utf8 demo.py
python -X utf8 evaluation.py
python -X utf8 -m unittest -v
```

| 回合 | 修錶師能看到的內容 | 進度判定 |
| --- | --- | --- |
| 第 1 輪 | 錶殼有撬痕，刻字欄位為空 | 即使引文出現在對話裡，開場也不能直接完成節點，回傳 `first_reply` |
| 第 2 輪，試算 A | 內蓋刻著「雨停後到北站」 | 提案引用「週五到南站」，本輪沒有這句話，回傳 `evidence_not_in_turn` |
| 第 2 輪，試算 B | 同一份回合快照 | 提案引用修錶師說出的「雨停後到北站」，玩家取得線索，下一節仍待觸發 |

A、B 使用相同的台詞和起始進度。兩次試算只有提案引文不同。

## 程式怎麼讀

- [demo.py](demo.py) 的 `actor_input` 只取角色需要的欄位。這段示範用固定台詞代替模型回覆。
- [runtime.py](runtime.py) 的 `reveal_view` 依回合開始時的快照決定可見資訊。`adjudicate_beat_done` 檢查節點是否已啟動、引文長度及出處。`progress_view` 整理玩家可見的進度。
- [test_demo.py](test_demo.py) 有 9 項測試，包含第一輪保留線索、禁止同輪啟動並完成、限定引用玩家原話，以及結局後的重複提案。

## 驗證範圍

**逐字引用只能證明說過這句話。** 其中一項反例測試用「今天下雨了」當證據。只要當輪對話真的有這句話，且其他條件成立，檢查就會放行。判斷這句話能否證明「已讀出刻字」仍是提出進度更新的記錄員要做的事。

`runtime.py` 的回合裁決、線索視圖和文字正規化邏輯取自 Character Runtime 的 `roleplay/plot.py` 與 `roleplay/scenario.py`。此處精簡了資料型別和註解，另寫了懷錶情境、輸入範例及測試。未包含完整劇本、模型推論、網路服務、資料庫或多人同時操作的處理。這些測試僅驗證本機狀態轉換，無法推論模型自行猜中謎底的機率。

**Scope.** The turn checks and clue views are extracted from Character Runtime. The data types are reduced and the dialogue, wrapper and tests are specific to this example. Run the commands above using Python 3.12+ with the standard library. No external services are involved.
