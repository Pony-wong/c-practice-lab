#include <stdio.h>

void save(const char *mode, const char *text) {
    FILE *f = fopen("t.txt", mode);
    fprintf(f, "%s", text);
    fclose(f);
}

int main(void) {
    char s[20];
    save("w", "AB");
    save("a", "C");
    save("w", "D");
    save("a", "E");
    FILE *f = fopen("t.txt", "r");
    fscanf(f, "%19s", s);
    fclose(f);
    printf("%s\n", s);
    return 0;
}
