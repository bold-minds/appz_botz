package notify_test

import (
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"app/notify"
)

type fakeSender struct{ sent []string }

func (f *fakeSender) Send(to, body string) error {
	f.sent = append(f.sent, to+": "+body)
	return nil
}

func TestWelcome(t *testing.T) {
	s := &fakeSender{}
	require.NoError(t, notify.Welcome(s, "ana@example.com"))
	assert.Equal(t, []string{"ana@example.com: Welcome aboard"}, s.sent)
}
