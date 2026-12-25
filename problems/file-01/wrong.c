#include <stdio.h>

int main(void) {
    FILE *f = fopen("bill.txt", "r");
    if (f == NULL) {
        return 0;
    }
    int x, count = 0, sum = 0;
    while (!feof(f)) {
        fscanf(f, "%d", &x);
        count++;
        sum += x;
    }
    fclose(f);
    printf("%d %d\n", count, sum);
    return 0;
}
