package features_test

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"testing"

	"github.com/cucumber/godog"
)

type shelf struct {
	bin, dir string
}

func (s *shelf) reads(ctx context.Context, args ...string) (string, error) {
	cmd := exec.CommandContext(ctx, s.bin, args...)
	cmd.Env = append(os.Environ(), "READS_DIR="+s.dir)
	out, err := cmd.Output()
	return string(out), err
}

func (s *shelf) emmaIsOnSummerReads(ctx context.Context) error {
	_, err := s.reads(ctx, "add", "Summer Reads", "Emma")
	return err
}

func (s *shelf) youAddDuneToSummerReads(ctx context.Context) error {
	_, err := s.reads(ctx, "add", "Summer Reads", "Dune")
	return err
}

func (s *shelf) summerReadsHoldsTwoBooks(ctx context.Context) error {
	out, err := s.reads(ctx, "count", "Summer Reads")
	if err != nil {
		return err
	}
	return sameCount(out, 2)
}

func sameCount(out string, want int) error {
	got, err := strconv.Atoi(strings.TrimSpace(out))
	if err != nil || got != want {
		return fmt.Errorf("counted %q, wanted %d", out, want)
	}
	return nil
}

func TestFeatures(t *testing.T) {
	bin := filepath.Join(t.TempDir(), "reads")
	if out, err := exec.Command("go", "build", "-o", bin, "../cmd/reads").CombinedOutput(); err != nil {
		t.Fatalf("build reads: %v\n%s", err, out)
	}
	suite := godog.TestSuite{
		ScenarioInitializer: func(sc *godog.ScenarioContext) {
			s := &shelf{bin: bin, dir: t.TempDir()}
			sc.Given(`^Emma is on Summer Reads$`, s.emmaIsOnSummerReads)
			sc.When(`^you add Dune to Summer Reads$`, s.youAddDuneToSummerReads)
			sc.Then(`^Summer Reads holds 2 books$`, s.summerReadsHoldsTwoBooks)
		},
		Options: &godog.Options{Format: "pretty", Paths: []string{"reading_list.feature"}, Strict: true, TestingT: t},
	}
	if suite.Run() != 0 {
		t.Fatal("the scenarios failed")
	}
}
