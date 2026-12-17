# SQLite 備份還原驗證｜作業二

延伸[作業一](https://github.com/jeanweiii/backup-restore-drill)的資料檢查，以兩個合成副本驗證 A1 金額互抵。可獨立執行，無需下載作業一。

## 重現

使用 Python 3.9 以上版本，僅需標準函式庫。解壓縮後，在含有 experiment.py 和 reference.csv 的資料夾開啟終端機。

```sh
python experiment.py
```

Windows 也可使用 py，WSL 可使用 python3。程式讀取固定的 100 筆模擬清冊，各自在暫存目錄建庫、關閉資料庫、複製並唯讀開啟。每次執行會覆寫 output 下同名結果，sample 保留原始實測輸出。

| 副本 | 筆數 | 總額 | 原檢查 | 加入逐筆核對 | 差異 |
|---|---:|---:|---|---|---:|
| normal | 100 | 50,500 | PASS | PASS | 0 |
| offset | 100 | 50,500 | PASS | FAIL | 2 |

results.csv 列出 SHA-256、SQLite 完整性、筆數、總額與判定。請比對同一列的兩個雜湊，SQLite 版本不同時檔案雜湊可能不同。differences.csv 列出第 10 筆 100 → 101 及第 11 筆 110 → 109。sample/run.txt 為終端機輸出。最後出現 Verified 2 cases and 2 differences 代表兩個判定都符合預期。非預期結果會以非零狀態結束。

## 驗證範圍

SHA-256 在產生副本後、還原前計算，只驗證複製一致性。清冊獨立存放，兩份模擬資料都由它建立，未測試清冊來源的可信度。這裡只重現作業一的資料檢查，不含 RPO、RTO、工單核准或外送過濾。未傳送資料至 AI 服務。
