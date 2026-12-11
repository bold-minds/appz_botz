package api_test

import (
	"io"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"app/api"
)

func TestGreeting(t *testing.T) {
	res, err := api.New().Test(httptest.NewRequest(http.MethodGet, "/api/greeting?name=Ana", nil))
	require.NoError(t, err)
	body, err := io.ReadAll(res.Body)
	require.NoError(t, err)
	assert.Equal(t, http.StatusOK, res.StatusCode)
	assert.JSONEq(t, `{"greeting":"Hello, Ana"}`, string(body))
}
