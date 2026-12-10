package features_test

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"

	"github.com/cucumber/godog"
)

type world struct {
	bin, dir, out string
}

func (w *world) notes(ctx context.Context, args ...string) (string, error) {
	cmd := exec.CommandContext(ctx, w.bin, args...)
	cmd.Env = append(os.Environ(), "NOTES_DIR="+w.dir)
	out, err := cmd.Output()
	return string(out), err
}

func (w *world) theNoteIsSaved(text string) error {
	return os.WriteFile(filepath.Join(w.dir, "notes.json"), []byte(`["`+text+`"]`), 0o600)
}

func (w *world) iListMyNotes(ctx context.Context) error {
	var err error
	w.out, err = w.notes(ctx, "list")
	return err
}

func (w *world) iSee(text string) error {
	return listed(w.out, text)
}

func listed(out, text string) error {
	if !strings.Contains(out, text) {
		return fmt.Errorf("listed %q, wanted %q", out, text)
	}
	return nil
}

func TestFeatures(t *testing.T) {
	bin := filepath.Join(t.TempDir(), "notes")
	if out, err := exec.Command("go", "build", "-o", bin, "../cmd/notes").CombinedOutput(); err != nil {
		t.Fatalf("build notes: %v\n%s", err, out)
	}
	suite := godog.TestSuite{
		ScenarioInitializer: func(sc *godog.ScenarioContext) {
			w := &world{bin: bin, dir: t.TempDir()}
			sc.Step(`^the note "([^"]*)" is saved$`, w.theNoteIsSaved)
			sc.Step(`^I list my notes$`, w.iListMyNotes)
			sc.Step(`^I see "([^"]*)"$`, w.iSee)
		},
		Options: &godog.Options{Format: "pretty", Paths: []string{"list_notes.feature"}, Strict: true, TestingT: t},
	}
	if suite.Run() != 0 {
		t.Fatal("the scenarios failed")
	}
}
