// Package ledger keeps the household's transactions in ~/.ledger/ledger.json.
package ledger

import "time"

type Tx struct {
	Date    time.Time `json:"date"`
	Payee   string    `json:"payee"`
	Cents   int64     `json:"cents"`
	Account string    `json:"account"`
}

type Ledger struct{ path string }

func Open(path string) (*Ledger, error)    { return &Ledger{path: path}, nil }
func (l *Ledger) Add(txs ...Tx) error      { return nil }
func (l *Ledger) List(account string) []Tx { return nil }
