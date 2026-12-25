#include <stdio.h>

int main(void) {
    int n, x, sum = 0;
    FILE *out = fopen("note.txt", "w");
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%d", &x);
        fprintf(out, "%d\n", x);
    }
    FILE *in = fopen("note.txt", "r");
    while (fscanf(in, "%d", &x) == 1) {
        sum += x;
    }
    fclose(in);
    fclose(out);
    printf("%d\n", sum);
    return 0;
}
