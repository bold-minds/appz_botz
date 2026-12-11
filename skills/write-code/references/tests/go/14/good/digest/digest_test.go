package digest_test

import (
	"errors"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/mock"
	"github.com/stretchr/testify/require"

	"app/digest"
)

type mockSender struct{ mock.Mock }

func (m *mockSender) Send(to, subject, body string) error {
	return m.Called(to, subject, body).Error(0)
}

func TestSend(t *testing.T) {
	s := &mockSender{}
	s.On("Send", "ana@example.com", "Today's pages", "One\nTwo").Return(nil)
	require.NoError(t, digest.Send(s, "ana@example.com", []string{"One", "Two"}))
	s.AssertExpectations(t)
}

func TestSendWrapsAFailure(t *testing.T) {
	boom := errors.New("boom")
	s := &mockSender{}
	s.On("Send", "ana@example.com", "Today's pages", "One").Return(boom)
	assert.ErrorIs(t, digest.Send(s, "ana@example.com", []string{"One"}), boom)
}
