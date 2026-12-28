// Command summary renders a DeshPulse JSON briefing as a GitHub job summary.
package main

import (
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"net/url"
	"os"
	"strings"
)

type briefing struct {
	Profile struct {
		Name string `json:"name"`
	} `json:"profile"`
	Items []item `json:"items"`
}

type item struct {
	Title   string   `json:"title"`
	URL     string   `json:"url"`
	Source  string   `json:"source"`
	Region  string   `json:"region"`
	Topic   string   `json:"topic"`
	Score   int      `json:"score"`
	Reasons []string `json:"reasons"`
}

func markdownText(value string) string {
	value = strings.Join(strings.Fields(value), " ")
	for _, char := range []string{"\\", "[", "]", "|", "`", "*", "_"} {
		value = strings.ReplaceAll(value, char, "\\"+char)
	}
	return value
}

func safeURL(value string) string {
	parsed, err := url.Parse(value)
	if err != nil || (parsed.Scheme != "https" && parsed.Scheme != "http") || parsed.Host == "" {
		return ""
	}
	return parsed.String()
}

func render(data briefing) string {
	name := markdownText(data.Profile.Name)
	if name == "" {
		name = "Public interest"
	}
	var out strings.Builder
	fmt.Fprintf(&out, "## DeshPulse — %s\n\n", name)
	fmt.Fprintf(&out, "**%d stories**\n\n", len(data.Items))
	if len(data.Items) == 0 {
		out.WriteString("No stories matched this profile in the selected time window.\n")
		return out.String()
	}
	for _, story := range data.Items {
		title := markdownText(story.Title)
		link := safeURL(story.URL)
		if title == "" {
			title = "Untitled story"
		}
		if link != "" {
			fmt.Fprintf(&out, "- [%s](%s)", title, link)
		} else {
			fmt.Fprintf(&out, "- %s", title)
		}
		meta := []string{story.Source, story.Region, story.Topic}
		clean := make([]string, 0, len(meta))
		for _, part := range meta {
			if strings.TrimSpace(part) != "" {
				clean = append(clean, markdownText(part))
			}
		}
		if len(clean) > 0 {
			fmt.Fprintf(&out, " — %s", strings.Join(clean, " · "))
		}
		fmt.Fprintf(&out, " · score %d/100\n", story.Score)
		for _, reason := range story.Reasons {
			fmt.Fprintf(&out, "  - %s\n", markdownText(reason))
		}
	}
	return out.String()
}

func run(args []string, stdout, stderr io.Writer, lookupEnv func(string) (string, bool)) error {
	flags := flag.NewFlagSet("summary", flag.ContinueOnError)
	flags.SetOutput(stderr)
	input := flags.String("input", "briefing.json", "DeshPulse briefing JSON file")
	if err := flags.Parse(args); err != nil {
		return err
	}
	contents, err := os.ReadFile(*input)
	if err != nil {
		return fmt.Errorf("read briefing: %w", err)
	}
	var data briefing
	if err := json.Unmarshal(contents, &data); err != nil {
		return fmt.Errorf("parse briefing JSON: %w", err)
	}
	if data.Items == nil {
		return errors.New("briefing JSON must contain an items array")
	}
	output := render(data)
	if path, ok := lookupEnv("GITHUB_STEP_SUMMARY"); ok && path != "" {
		file, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
		if err != nil {
			return fmt.Errorf("open GitHub step summary: %w", err)
		}
		defer file.Close()
		_, err = io.WriteString(file, output)
		return err
	}
	_, err = io.WriteString(stdout, output)
	return err
}

func main() {
	if err := run(os.Args[1:], os.Stdout, os.Stderr, os.LookupEnv); err != nil {
		fmt.Fprintln(os.Stderr, "deshpulse-summary:", err)
		os.Exit(1)
	}
}
