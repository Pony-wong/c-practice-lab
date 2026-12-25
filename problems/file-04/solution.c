#include <stdio.h>

int main(void) {
    FILE *f = fopen("diary.txt", "r");
    if (f == NULL) {
        printf("no file\n");
        return 0;
    }
    int c, lines = 0;
    while ((c = fgetc(f)) != EOF) {
        if (c == '\n') {
            lines++;
        }
    }
    fclose(f);
    printf("%d\n", lines);
    return 0;
}
