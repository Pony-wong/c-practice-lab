#include <stdio.h>

int main(void) {
    char name[21];
    int score, count = 0;
    FILE *in = fopen("scores.txt", "r");
    FILE *out = fopen("pass.txt", "w");
    if (in == NULL || out == NULL) {
        return 0;
    }
    while (fscanf(in, "%20s %d", name, &score) == 2) {
        if (score >= 60) {
            fprintf(out, "%s\n", name);
            count++;
        }
    }
    fclose(in);
    fclose(out);
    printf("%d\n", count);
    return 0;
}
