package notify_test

import (
	"errors"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/mock"
	"github.com/stretchr/testify/require"

	"app/notify"
)

type mockSender struct{ mock.Mock }

func (m *mockSender) Send(to, body string) error {
	return m.Called(to, body).Error(0)
}

func TestWelcome(t *testing.T) {
	s := &mockSender{}
	s.On("Send", "ana@example.com", "Welcome aboard").Return(nil)
	require.NoError(t, notify.Welcome(s, "ana@example.com"))
	s.AssertExpectations(t)
}

func TestWelcomeWrapsAFailure(t *testing.T) {
	boom := errors.New("boom")
	s := &mockSender{}
	s.On("Send", "ana@example.com", "Welcome aboard").Return(boom)
	assert.ErrorIs(t, notify.Welcome(s, "ana@example.com"), boom)
}
