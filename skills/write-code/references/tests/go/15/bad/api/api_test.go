package api_test

import (
	"io"
	"net/http"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"app/api"
)

func TestGreeting(t *testing.T) {
	app := api.New()
	go func() { _ = app.Listen("127.0.0.1:3917") }()
	time.Sleep(200 * time.Millisecond)
	res, err := http.Get("http://127.0.0.1:3917/api/greeting?name=Ana")
	require.NoError(t, err)
	body, err := io.ReadAll(res.Body)
	require.NoError(t, err)
	assert.Equal(t, http.StatusOK, res.StatusCode)
	assert.JSONEq(t, `{"greeting":"Hello, Ana"}`, string(body))
}
